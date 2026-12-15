#!/usr/bin/env python3
"""
Cross-platform Paperclip AI + FreeLLMAPI setup helper (Windows, macOS, Linux).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
CONFIG_FILE = HERE / "config.txt"
SERVER_LOG = HERE / "paperclip-server.log"

PAPERCLIP_HOST = "0.0.0.0"
PAPERCLIP_PORT = 3100  # Change to any specific port you want
PAPERCLIP_URL = f"http://127.0.0.1:{PAPERCLIP_PORT}"
GATEWAY_URL = "http://127.0.0.1:3001/v1"
COMPANY_NAME = "Shamim Company"
AGENT_NAME = "CEO"
SECRET_NAME = "FREELLMAPI_UNIFIED_KEY"
PAPERCLIP_PACKAGE = "paperclipai@latest"


def read_unified_api_key() -> str:
    if not CONFIG_FILE.is_file():
        raise FileNotFoundError(
            f"Could not find {CONFIG_FILE}.\n"
            "Place your existing config.txt in the same folder as this script."
        )

    for raw_line in CONFIG_FILE.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line or line.startswith(("#", ";")) or "=" not in line:
            continue

        key, value = line.split("=", 1)
        if key.strip() == "UNIFIED_API_KEY":
            value = value.strip().strip('"').strip("'")
            if value and value != "*****":
                return value
            raise ValueError("UNIFIED_API_KEY is empty or is only a masked placeholder.")

    raise ValueError("UNIFIED_API_KEY was not found in config.txt.")


def find_command(*names: str) -> str:
    for name in names:
        found = shutil.which(name)
        if found:
            return found
    raise RuntimeError(
        f"Could not find any of these commands: {', '.join(names)}. "
        "Install Node.js LTS from https://nodejs.org and reopen the terminal."
    )


def _is_windows_admin() -> bool:
    if os.name != "nt":
        return False
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def _ensure_non_root_user() -> tuple[str, str] | None:
    """If running as root on Unix, ensure a non-root user exists and return (username, home_dir)."""
    if os.name == "nt" or not hasattr(os, "geteuid") or os.geteuid() != 0:
        return None
    try:
        import pwd
    except ImportError:
        return None

    target_user = os.environ.get("SUDO_USER")
    if not target_user or target_user == "root":
        target_user = "paperclip"
        try:
            pwd.getpwnam(target_user)
        except KeyError:
            if shutil.which("useradd"):
                subprocess.run(
                    ["useradd", "-m", "-s", "/bin/bash", target_user],
                    check=True,
                )
            elif shutil.which("adduser"):
                subprocess.run(
                    ["adduser", "--disabled-password", "--gecos", "", target_user],
                    check=True,
                )
            else:
                raise RuntimeError(
                    "Running as root without SUDO_USER, and could not create a non-root user."
                )

    pw = pwd.getpwnam(target_user)
    return pw.pw_name, pw.pw_dir


def _wrap_unix_non_root(cmd: list[str], non_root: tuple[str, str] | None, home_dir: str) -> list[str]:
    """Wrap command with runuser/sudo if Python is running as root."""
    if not non_root:
        return cmd
    username, _ = non_root
    if shutil.which("runuser"):
        return ["runuser", "-u", username, "--", "env", f"HOME={home_dir}", *cmd]
    if shutil.which("sudo"):
        return ["sudo", "-u", username, "-H", *cmd]
    raise RuntimeError("Neither 'runuser' nor 'sudo' is available to drop root for Paperclip.")





def api_request(
    url: str,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = 15,
) -> Any:
    req_headers = {"Accept": "application/json"}
    if headers:
        req_headers.update(headers)

    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        req_headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8")
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} on {method} {url}: {err_body}") from exc


def is_paperclip_running() -> bool:
    for base in (PAPERCLIP_URL, "http://localhost:3100"):
        for path in ("/api/health", "/api/companies", "/"):
            req = urllib.request.Request(f"{base}{path}", method="GET")
            try:
                with urllib.request.urlopen(req, timeout=2) as resp:
                    if resp.status < 500:
                        return True
            except urllib.error.HTTPError as exc:
                # Server is up and responding (e.g., 401/403/404)
                if exc.code < 500:
                    return True
            except Exception:
                continue
    return False



def _repair_corrupt_embedded_db(instance_dir: Path) -> None:
    """Wipe embedded Postgres db folder if a previous boot left it half-initialized."""
    db_dir = instance_dir / "db"
    if db_dir.is_dir() and not (db_dir / "global" / "pg_control").is_file():
        print("[WARN] Incomplete embedded PostgreSQL folder detected; resetting db/...")
        shutil.rmtree(db_dir, ignore_errors=True)


def _clean_env() -> dict[str, str]:
    env = os.environ.copy()
    env["npm_config_yes"] = "true"
    env["CI"] = "true"

    # Enable LAN/VPN access
    env["PAPERCLIP_BIND"] = "lan"
    env["HOST"] = PAPERCLIP_HOST
    env["PORT"] = str(PAPERCLIP_PORT)

    env["PAPERCLIP_DEPLOYMENT_MODE"] = "authenticated"
    env["PAPERCLIP_DEPLOYMENT_EXPOSURE"] = "private"

    return env


def _force_local_trusted33(config_json: Path, non_root: tuple[str, str] | None) -> bool:
    """Ensure Paperclip config.json uses local_trusted mode; returns True if modified."""
    if not config_json.is_file():
        return False
    try:
        cfg = json.loads(config_json.read_text(encoding="utf-8"))
        server_cfg = cfg.setdefault("server", {})
        if server_cfg.get("deploymentMode") != "local_trusted":
            server_cfg["deploymentMode"] = "local_trusted"
            server_cfg["host"] = "127.0.0.1"
            config_json.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
            if non_root:
                import pwd

                pw = pwd.getpwnam(non_root[0])
                os.chown(config_json, pw.pw_uid, pw.pw_gid)
            return True
    except Exception:
        pass
    return False

def _force_local_trusted(
    config_json: Path,
    non_root: tuple[str, str] | None
) -> bool:
    """Configure Paperclip for authenticated LAN/VPN access."""

    if not config_json.is_file():
        raise FileNotFoundError(
            f"Paperclip configuration not found: {config_json}"
        )

    cfg = json.loads(config_json.read_text(encoding="utf-8"))
    server_cfg = cfg.setdefault("server", {})

    changed = False

    settings = {
        "bind": "lan",
        "host": PAPERCLIP_HOST,
        "port": PAPERCLIP_PORT,
        "deploymentMode": "authenticated",
        "exposure": "private",
    }

    for key, value in settings.items():
        if server_cfg.get(key) != value:
            server_cfg[key] = value
            changed = True

    # Remove stale custom binding configuration.
    if server_cfg.get("customBindHost") is not None:
        server_cfg["customBindHost"] = None
        changed = True

    if changed:
        config_json.write_text(
            json.dumps(cfg, indent=2),
            encoding="utf-8"
        )

        if non_root:
            import pwd

            pw = pwd.getpwnam(non_root[0])
            os.chown(
                config_json,
                pw.pw_uid,
                pw.pw_gid
            )

        print("[OK] Paperclip configured for LAN/VPN access.")

    return changed

def ensure_paperclip_ready() -> None:
    non_root = _ensure_non_root_user()
    base_home = Path(non_root[1]) if non_root else Path.home()

    instance_dir = base_home / ".paperclip" / "instances" / "default"
    config_json = instance_dir / "config.json"
    
    if is_paperclip_running():
        print("[INFO] Paperclip is already running.")
        print("[WARN] Restart Paperclip to apply remote-access settings.")
    return


    npx_cmd = find_command("npx.cmd", "npx") if os.name == "nt" else find_command("npx")
    non_root = _ensure_non_root_user()
    base_home = Path(non_root[1]) if non_root else Path.home()

    instance_dir = base_home / ".paperclip" / "instances" / "default"
    config_json = instance_dir / "config.json"

    _repair_corrupt_embedded_db(instance_dir)
    env = _clean_env()

    if not config_json.is_file():
        print("[INFO] Running non-interactive Paperclip onboarding...")
        onboard_cmd = [npx_cmd, "--yes", PAPERCLIP_PACKAGE, "onboard", "--yes"]
        if os.name == "nt" and _is_windows_admin():
            onboard_str = subprocess.list2cmdline(onboard_cmd)
            subprocess.Popen(
                ["runas", "/trustlevel:0x20000", f'cmd.exe /c "{onboard_str}"']
            )
            for _ in range(60):
                if config_json.is_file():
                    break
                time.sleep(1)
        else:
            wrapped_onboard = _wrap_unix_non_root(onboard_cmd, non_root, str(base_home))
            subprocess.run(
                wrapped_onboard,
                env=env,
                cwd=str(base_home),
                check=True,
            )

    # <-- CALL IT RIGHT HERE before launching the server
    if _force_local_trusted(config_json, non_root):
        print("[INFO] Configured Paperclip for authenticated remote access.")

    print("[INFO] Starting Paperclip server...")
    cmd = [npx_cmd, "--yes", PAPERCLIP_PACKAGE, "run"]
    proc = None
    log_fp = None

    if sys.platform == "win32":
        cmd_str = subprocess.list2cmdline(cmd)
        if _is_windows_admin():
            subprocess.Popen(
                ["runas", "/trustlevel:0x20000", f'cmd.exe /k "{cmd_str}"']
            )
        else:
            subprocess.Popen(
                ["cmd.exe", "/k", cmd_str],
                env=env,
                creationflags=subprocess.CREATE_NEW_CONSOLE,
            )
    elif sys.platform == "darwin":
        wrapped_cmd = _wrap_unix_non_root(cmd, non_root, str(base_home))
        quoted_cmd = " ".join(shlex.quote(arg) for arg in wrapped_cmd)
        apple_script = f'tell application "Terminal" to do script "{quoted_cmd}"'
        subprocess.Popen(["osascript", "-e", apple_script], env=env)
    else:
        wrapped_cmd = _wrap_unix_non_root(cmd, non_root, str(base_home))
        print(f"[INFO] Logging server output to {SERVER_LOG}...")
        log_fp = open(SERVER_LOG, "w", encoding="utf-8", errors="replace")
        proc = subprocess.Popen(
            wrapped_cmd,
            env=env,
            cwd=str(base_home),
            stdout=log_fp,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )

    for sec in range(1, 121):
        time.sleep(1)
        if proc is not None and proc.poll() is not None:
            if log_fp:
                log_fp.flush()
            tail = (
                SERVER_LOG.read_text(encoding="utf-8", errors="replace")[-1500:]
                if SERVER_LOG.is_file()
                else ""
            )
            raise RuntimeError(
                f"Paperclip exited early (code {proc.returncode}). Recent log:\n{tail}"
            )
        if is_paperclip_running():
            print(f"[OK] Paperclip is running (booted in {sec}s).")
            return
        if sec % 15 == 0:
            print(f"       ...still waiting for Paperclip ({sec}s)")

    if log_fp:
        log_fp.flush()
    tail = (
        SERVER_LOG.read_text(encoding="utf-8", errors="replace")[-1500:]
        if SERVER_LOG.is_file()
        else "Check the opened terminal window for server logs."
    )
    raise RuntimeError(
        f"Paperclip API did not become available at {PAPERCLIP_URL} within 120s.\n"
        f"Details:\n{tail}"
    )


def discover_model(api_key: str) -> str:
    try:
        headers = {
            "x-api-key": api_key,
            "Authorization": f"Bearer {api_key}",
        }
        result = api_request(f"{GATEWAY_URL}/models", headers=headers, timeout=5)
        data = result.get("data", []) if isinstance(result, dict) else []
        if data and isinstance(data[0], dict) and data[0].get("id"):
            return str(data[0]["id"])
    except Exception:
        pass

    # Check config.txt for MODEL / CLAUDE_MODEL before prompting interactively
    if CONFIG_FILE.is_file():
        for raw_line in CONFIG_FILE.read_text(encoding="utf-8-sig").splitlines():
            line = raw_line.strip()
            if not line or line.startswith(("#", ";")) or "=" not in line:
                continue
            key, value = line.split("=", 1)
            if key.strip() in ("MODEL", "CLAUDE_MODEL", "ANTHROPIC_MODEL"):
                val = value.strip().strip('"').strip("'")
                if val:
                    return val

    if not sys.stdin.isatty():
        return "claude-sonnet-4-6"

    print("[INFO] Automatic model discovery unavailable.", flush=True)
    model = input("Enter an exact FreeLLMAPI model ID [claude-sonnet-4-6]: ").strip()
    return model or "claude-sonnet-4-6"



def normalize_list(response: Any, *keys: str) -> list[dict[str, Any]]:
    if isinstance(response, list):
        return response
    if isinstance(response, dict):
        for k in keys:
            if isinstance(response.get(k), list):
                return response[k]
        return [response] if response else []
    return []


def main() -> None:
    print("\n=== PAPERCLIP CROSS-PLATFORM AUTOMATIC SETUP ===")

    # If invoked as root on Unix, start server first, then run API setup as the paperclip user
    if "--configure-only" not in sys.argv:
        api_key = read_unified_api_key()
        print("[OK] Loaded UNIFIED_API_KEY from config.txt.")
        ensure_paperclip_ready()

        # <-- ADD THE WORKER HANDOFF BLOCK RIGHT HERE
        non_root = _ensure_non_root_user()
        if non_root:
            worker_script = Path("/tmp/paperclip_setup_worker.py")
            shutil.copy2(Path(__file__).resolve(), worker_script)
            worker_script.chmod(0o755)
            env = _clean_env()
            env["PAPERCLIP_SETUP_API_KEY"] = api_key
            env["HOME"] = non_root[1]
            wrapped = _wrap_unix_non_root(
                [sys.executable, str(worker_script), "--configure-only"],
                non_root,
                non_root[1],
            )
            try:
                subprocess.run(wrapped, env=env, cwd=non_root[1], check=True)
            finally:
                worker_script.unlink(missing_ok=True)
            return
    else:
        api_key = os.environ["PAPERCLIP_SETUP_API_KEY"]

    model = discover_model(api_key)
    print(f"[OK] Model selected: {model}")

    companies_raw = api_request(f"{PAPERCLIP_URL}/api/companies")
    companies = normalize_list(companies_raw, "companies", "data")
    existing_company = next((c for c in companies if c.get("name") == COMPANY_NAME), None)

    if existing_company:
        company_id = existing_company["id"]
        print(f"[OK] Existing company: {COMPANY_NAME} ({company_id})")
    else:
        new_company = api_request(
            f"{PAPERCLIP_URL}/api/companies",
            method="POST",
            payload={
                "name": COMPANY_NAME,
                "description": "AI-powered company managed by Paperclip",
            },
        )
        company_id = new_company["id"]
        print(f"[OK] Created company: {COMPANY_NAME} ({company_id})")

    secrets_url = f"{PAPERCLIP_URL}/api/companies/{company_id}/secrets"
    secrets = normalize_list(api_request(secrets_url), "secrets", "data")
    existing_secret = next((s for s in secrets if s.get("name") == SECRET_NAME), None)

    if existing_secret:
        secret_id = existing_secret["id"]
        print("[INFO] Existing API secret found. Keeping existing secret unchanged.")
    else:
        new_secret = api_request(
            secrets_url,
            method="POST",
            payload={
                "name": SECRET_NAME,
                "value": api_key,
                "description": "FreeLLMAPI unified key for Claude Code agents",
            },
        )
        secret_id = new_secret["id"]
        print("[OK] API key stored in Paperclip encrypted secrets.")

    agents_url = f"{PAPERCLIP_URL}/api/companies/{company_id}/agents"
    agents = normalize_list(api_request(agents_url), "agents", "data")
    existing_agent = next(
        (
            a
            for a in agents
            if a.get("name") == AGENT_NAME and a.get("role") == "ceo"
        ),
        None,
    )

    if existing_agent:
        print(
            f"[INFO] CEO already exists (ID: {existing_agent['id']}). Skipping creation."
        )
    else:
        agent_payload = {
            "name": AGENT_NAME,
            "role": "ceo",
            "title": "Chief Executive Officer",
            "reportsTo": None,
            "capabilities": (
                "Company strategy, planning, task delegation and execution oversight."
            ),
            "adapterType": "claude_local",
            "adapterConfig": {
                "model": model,
                "env": {
                    "ANTHROPIC_BASE_URL": GATEWAY_URL,
                    "ANTHROPIC_API_KEY": {
                        "type": "secret_ref",
                        "secretId": secret_id,
                        "version": "latest",
                    },
                },
            },
            "runtimeConfig": {
                "heartbeat": {
                    "enabled": False,
                }
            },
        }
        new_agent = api_request(agents_url, method="POST", payload=agent_payload)
        print(f"[OK] CEO agent created (ID: {new_agent.get('id')}).")

    print("\n====================================")
    print("PAPERCLIP SETUP FINISHED")
    print("====================================")
    print(f"Company : {COMPANY_NAME}")
    print(f"Gateway : {GATEWAY_URL}")
    print(f"Model   : {model}")
    print("Adapter : claude_local")
    print("Secret  : Encrypted in Paperclip")
    print(f"\nOpen: {PAPERCLIP_URL}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"\n[ERROR] {exc}", file=sys.stderr)
        sys.exit(1)
