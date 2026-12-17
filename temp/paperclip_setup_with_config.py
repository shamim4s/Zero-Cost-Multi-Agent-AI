#!/usr/bin/env python3
"""
Cross-platform Paperclip AI + FreeLLMAPI setup helper (Windows, macOS, Linux).
Uses System PostgreSQL on Linux to avoid embedded-postgres shared library issues,
and automatically prebuilds Company, Secret, and CEO Agent with zero manual sign-in.
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
CONFIG_FILE = HERE / "config.txt"
SERVER_LOG = HERE / "paperclip-server.log"

PAPERCLIP_HOST = "0.0.0.0"
PAPERCLIP_PORT = 3100
PAPERCLIP_URL = f"http://127.0.0.1:{PAPERCLIP_PORT}"
GATEWAY_URL = "http://127.0.0.1:3001"
COMPANY_NAME = "Shamim Company"
AGENT_NAME = "CEO"
SECRET_NAME = "FREELLMAPI_UNIFIED_KEY"
PAPERCLIP_PACKAGE = "paperclipai@latest"

# System PostgreSQL credentials
PG_DB_USER = "paperclip"
PG_DB_PASS = "paperclip_local_db_2026"
PG_DB_NAME = "paperclip"
PG_DB_PORT = 5432
SYSTEM_DATABASE_URL = f"postgresql://{PG_DB_USER}:{PG_DB_PASS}@127.0.0.1:{PG_DB_PORT}/{PG_DB_NAME}"

UNIFIED_API_KEY = ""
PUBLIC_IP = ""
DOMAIN = ""
PAPERCLIP_BOARD_TOKEN = ""


def normalize_host(value: str) -> str:
    value = (value or "").strip()
    if not value:
        return ""
    parsed = urlsplit(value if "://" in value else f"//{value}")
    return (parsed.hostname or "").lower().rstrip(".")


def get_paperclip_access_url() -> str:
    if DOMAIN:
        host = normalize_host(DOMAIN)
    elif PUBLIC_IP:
        host = normalize_host(PUBLIC_IP)
    else:
        host = "localhost"
    return f"http://{host}:{PAPERCLIP_PORT}"


def read_config() -> dict[str, str]:
    if not CONFIG_FILE.is_file():
        raise FileNotFoundError(
            f"Could not find {CONFIG_FILE}.\n"
            "Place your existing config.txt in the same folder as this script."
        )

    config = {
        "UNIFIED_API_KEY": "",
        "PUBLIC_IP": "",
        "DOMAIN": "",
        "PAPERCLIP_BOARD_TOKEN": "",
        "DATABASE_URL": "",
    }

    for raw_line in CONFIG_FILE.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line or line.startswith(("#", ";")) or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key in config:
            config[key] = value

    if not config["UNIFIED_API_KEY"] or config["UNIFIED_API_KEY"] == "*****":
        raise ValueError("UNIFIED_API_KEY is empty or is only a masked placeholder.")

    return config


def load_runtime_config() -> None:
    global UNIFIED_API_KEY, PUBLIC_IP, DOMAIN, PAPERCLIP_BOARD_TOKEN, SYSTEM_DATABASE_URL
    config = read_config()
    UNIFIED_API_KEY = config["UNIFIED_API_KEY"]
    PUBLIC_IP = config["PUBLIC_IP"]
    DOMAIN = config["DOMAIN"]
    PAPERCLIP_BOARD_TOKEN = config["PAPERCLIP_BOARD_TOKEN"]
    if config.get("DATABASE_URL"):
        SYSTEM_DATABASE_URL = config["DATABASE_URL"]


def find_command(*names: str) -> str:
    for name in names:
        found = shutil.which(name)
        if found:
            return found
    raise RuntimeError(
        f"Could not find any of these commands: {', '.join(names)}. "
        "Install Node.js LTS (v20+) and reopen the terminal."
    )


def _ensure_system_postgresql() -> str | None:
    """
    On Linux (when running as root), install and start native PostgreSQL,
    create the 'paperclip' user and database, and return the DATABASE_URL.
    """
    if os.name == "nt" or sys.platform == "darwin":
        return os.environ.get("DATABASE_URL") or None

    if hasattr(os, "geteuid") and os.geteuid() != 0:
        return os.environ.get("DATABASE_URL") or None

    print("[INFO] Ensuring System PostgreSQL is installed and running...")

    if not shutil.which("psql"):
        if shutil.which("apt-get"):
            env_apt = os.environ.copy()
            env_apt["DEBIAN_FRONTEND"] = "noninteractive"
            subprocess.run(["apt-get", "update", "-y"], env=env_apt, check=True)
            subprocess.run(
                ["apt-get", "install", "-y", "postgresql", "postgresql-contrib"],
                env=env_apt,
                check=True,
            )
        elif shutil.which("dnf"):
            subprocess.run(["dnf", "install", "-y", "postgresql-server", "postgresql-contrib"], check=True)
            subprocess.run(["postgresql-setup", "--initdb"], check=False)
        elif shutil.which("yum"):
            subprocess.run(["yum", "install", "-y", "postgresql-server", "postgresql-contrib"], check=True)
            subprocess.run(["postgresql-setup", "initdb"], check=False)
        elif shutil.which("apk"):
            subprocess.run(["apk", "add", "--no-cache", "postgresql", "postgresql-contrib"], check=True)
        else:
            raise RuntimeError("Could not detect package manager to install PostgreSQL automatically.")

    # Start PostgreSQL service
    if shutil.which("systemctl"):
        subprocess.run(["systemctl", "enable", "postgresql"], check=False)
        subprocess.run(["systemctl", "start", "postgresql"], check=False)
    if shutil.which("service"):
        subprocess.run(["service", "postgresql", "start"], check=False)

    # Wait up to 15s for PostgreSQL to accept connections
    for _ in range(15):
        res = subprocess.run(
            ["runuser", "-u", "postgres", "--", "pg_isready", "-h", "127.0.0.1", "-p", str()],
            capture_output=True,
        )
        if res.returncode == 0:
            break
        time.sleep(1)

    # Create role 'paperclip' if missing
    role_check = subprocess.run(
        [
            "runuser", "-u", "postgres", "--",
            "psql", "-tAc", f"SELECT 1 FROM pg_roles WHERE rolname='{PG_DB_USER}'"
        ],
        text=True,
        capture_output=True,
    )
    if "1" not in (role_check.stdout or ""):
        subprocess.run(
            [
                "runuser", "-u", "postgres", "--",
                "psql", "-c",
                f"CREATE USER {PG_DB_USER} WITH PASSWORD '{PG_DB_PASS}' SUPERUSER;"
            ],
            check=True,
        )
        print(f"[OK] Created PostgreSQL role: {PG_DB_USER}")
    else:
        subprocess.run(
            [
                "runuser", "-u", "postgres", "--",
                "psql", "-c",
                f"ALTER USER {PG_DB_USER} WITH PASSWORD '{PG_DB_PASS}' SUPERUSER;"
            ],
            check=True,
        )

    # Create database 'paperclip' if missing
    db_check = subprocess.run(
        [
            "runuser", "-u", "postgres", "--",
            "psql", "-tAc", f"SELECT 1 FROM pg_database WHERE datname='{PG_DB_NAME}'"
        ],
        text=True,
        capture_output=True,
    )
    if "1" not in (db_check.stdout or ""):
        subprocess.run(
            [
                "runuser", "-u", "postgres", "--",
                "psql", "-c",
                f"CREATE DATABASE {PG_DB_NAME} OWNER {PG_DB_USER};"
            ],
            check=True,
        )
        print(f"[OK] Created PostgreSQL database: {PG_DB_NAME}")

    print(f"[OK] System PostgreSQL ready on 127.0.0.1:{PG_DB_PORT}")
    return SYSTEM_DATABASE_URL


def _is_windows_admin() -> bool:
    if os.name != "nt":
        return False
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def _start_windows_restricted(
    cmd: list[str],
    env: dict[str, str],
    cwd: Path,
) -> subprocess.Popen | None:
    cmd_str = subprocess.list2cmdline(cmd)
    if _is_windows_admin():
        env_commands = []
        for key in (
            "PAPERCLIP_BIND",
            "PAPERCLIP_DEPLOYMENT_MODE",
            "PAPERCLIP_DEPLOYMENT_EXPOSURE",
            "PAPERCLIP_PUBLIC_URL",
            "DATABASE_URL",
            "HOST",
            "PORT",
        ):
            value = env.get(key)
            if value is not None:
                env_commands.append(f'set "{key}={value}"')
        env_commands.append(f'cd /d "{cwd}"')
        env_commands.append(cmd_str)
        runas_command = 'cmd.exe /d /k "' + " && ".join(env_commands) + '"'
        print("[INFO] Opening restricted non-admin CMD...")
        subprocess.Popen(["runas", "/trustlevel:0x20000", runas_command])
        return None

    return subprocess.Popen(
        ["cmd.exe", "/d", "/k", "call", cmd_str],
        cwd=str(cwd),
        env=env,
        creationflags=subprocess.CREATE_NEW_CONSOLE,
    )


def _ensure_non_root_user() -> tuple[str, str] | None:
    if os.name == "nt" or not hasattr(os, "geteuid") or os.geteuid() != 0:
        return None
    import pwd

    target_user = os.environ.get("SUDO_USER")
    if not target_user or target_user == "root":
        target_user = "paperclip"
        try:
            pwd.getpwnam(target_user)
        except KeyError:
            if shutil.which("useradd"):
                subprocess.run(["useradd", "-m", "-s", "/bin/bash", target_user], check=True)
            elif shutil.which("adduser"):
                subprocess.run(["adduser", "--disabled-password", "--gecos", "", target_user], check=True)
            else:
                raise RuntimeError("Running as root and could not create non-root user.")

    pw = pwd.getpwnam(target_user)
    return pw.pw_name, pw.pw_dir


def _ensure_unix_dirs_owned(non_root: tuple[str, str] | None) -> None:
    if not non_root:
        return
    import pwd

    username, home_str = non_root
    base_home = Path(home_str)
    pw = pwd.getpwnam(username)

    directories = [
        base_home,
        base_home / ".paperclip",
        base_home / ".npm",
        base_home / ".paperclip-cli",
    ]
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
        os.chown(directory, pw.pw_uid, pw.pw_gid)
        for root, dirs, files in os.walk(directory):
            os.chown(root, pw.pw_uid, pw.pw_gid)
            for d in dirs:
                os.chown(os.path.join(root, d), pw.pw_uid, pw.pw_gid)
            for f in files:
                os.chown(os.path.join(root, f), pw.pw_uid, pw.pw_gid)


def _wrap_unix_non_root(
    cmd: list[str],
    non_root: tuple[str, str] | None,
    home_dir: str,
    db_url: str | None = None,
) -> list[str]:
    if not non_root:
        return cmd

    username, _ = non_root
    env_vars = [
        f"HOME={home_dir}",
        f"USER={username}",
        f"LOGNAME={username}",
        f"NPM_CONFIG_CACHE={home_dir}/.npm",
    ]
    if db_url:
        env_vars.append(f"DATABASE_URL={db_url}")

    if shutil.which("runuser"):
        return [
            "runuser",
            "-u",
            username,
            "--",
            "env",
            *env_vars,
            *cmd,
        ]
    if shutil.which("sudo"):
        return [
            "sudo",
            "-u",
            username,
            "-H",
            "env",
            *env_vars,
            *cmd,
        ]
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

    if url.startswith(PAPERCLIP_URL + "/") and PAPERCLIP_BOARD_TOKEN:
        req_headers["Authorization"] = f"Bearer {PAPERCLIP_BOARD_TOKEN}"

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
    url = f"{PAPERCLIP_URL}/api/health"
    req = urllib.request.Request(url, headers={"Accept": "application/json"}, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return 200 <= resp.status < 300
    except Exception:
        return False


def _stop_existing_paperclip() -> None:
    if os.name == "nt":
        return
    try:
        res = subprocess.run(["pgrep", "-f", "paperclipai"], text=True, capture_output=True)
        for line in res.stdout.splitlines():
            pid = int(line.strip())
            if pid != os.getpid():
                try:
                    os.kill(pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
        time.sleep(2)
    except Exception:
        pass


def _clean_env(base_home: Path, db_url: str | None) -> dict[str, str]:
    env = os.environ.copy()
    env["HOME"] = str(base_home)
    env["NPM_CONFIG_CACHE"] = str(base_home / ".npm")
    env["npm_config_yes"] = "true"
    env["CI"] = "true"
    env["HOST"] = PAPERCLIP_HOST
    env["PORT"] = str(PAPERCLIP_PORT)
    if db_url:
        env["DATABASE_URL"] = db_url
    if env.get("PAPERCLIP_PUBLIC_URL"):
        env["PAPERCLIP_AUTH_PUBLIC_BASE_URL"] = env["PAPERCLIP_PUBLIC_URL"]
    return env


def _install_paperclip_cli(
    base_home: Path,
    non_root: tuple[str, str] | None,
    env: dict[str, str],
    db_url: str | None,
) -> Path:
    cli_dir = base_home / ".paperclip-cli"
    ext = ".cmd" if os.name == "nt" else ""
    paperclip_bin = cli_dir / "node_modules" / ".bin" / f"paperclipai{ext}"
    npm_cmd = find_command("npm.cmd", "npm") if os.name == "nt" else find_command("npm")

    if not paperclip_bin.is_file():
        print("[INFO] Installing Paperclip CLI locally (bypassing optional adapter postinstall scripts)...")
        install_cmd = _wrap_unix_non_root(
            [npm_cmd, "install", "--prefix", str(cli_dir), PAPERCLIP_PACKAGE, "--ignore-scripts"],
            non_root,
            str(base_home),
            db_url,
        )
        res = subprocess.run(install_cmd, env=env, cwd=str(base_home), text=True, capture_output=True)
        if res.returncode != 0:
            raise RuntimeError(
                f"npm install failed (exit {res.returncode}):\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
            )
        print("[OK] Paperclip CLI installed.")

    _ensure_unix_dirs_owned(non_root)

    if not paperclip_bin.is_file():
        raise RuntimeError(f"Expected binary not found after install: {paperclip_bin}")

    return paperclip_bin


def configure_paperclip_server(
    config_json: Path,
    non_root: tuple[str, str] | None,
    db_url: str | None,
    bootstrap_local: bool = False,
) -> bool:
    if not config_json.is_file():
        raise FileNotFoundError(f"Paperclip configuration not found: {config_json}")

    cfg = json.loads(config_json.read_text(encoding="utf-8"))
    server = cfg.setdefault("server", {})

    use_remote_auth = bool(DOMAIN or PUBLIC_IP) and not bootstrap_local
    target_mode = "authenticated" if use_remote_auth else "local_trusted"
    target_exposure = "private"
    target_bind = "lan" if use_remote_auth else "loopback"
    target_host = PAPERCLIP_HOST if use_remote_auth else "127.0.0.1"

    settings = {
        "deploymentMode": target_mode,
        "exposure": target_exposure,
        "bind": target_bind,
        "host": target_host,
        "port": PAPERCLIP_PORT,
        "serveUi": True,
    }

    changed = False
    for key, value in settings.items():
        if server.get(key) != value:
            server[key] = value
            changed = True

    existing = server.get("allowedHostnames", [])
    if not isinstance(existing, list):
        existing = []

    allowed = {normalize_host(host) for host in existing if normalize_host(host)}
    for value in [DOMAIN, PUBLIC_IP, "localhost", "127.0.0.1"]:
        host = normalize_host(value)
        if host:
            allowed.add(host)

    new_allowed = sorted(allowed)
    if server.get("allowedHostnames") != new_allowed:
        server["allowedHostnames"] = new_allowed
        changed = True

    auth = cfg.setdefault("auth", {})
    if auth.get("baseUrlMode") != "auto":
        auth["baseUrlMode"] = "auto"
        changed = True

    # Configure external System PostgreSQL if available
    if db_url:
        db_cfg = cfg.setdefault("database", {})
        if db_cfg.get("mode") != "postgres" or db_cfg.get("connectionString") != db_url:
            db_cfg["mode"] = "postgres"
            db_cfg["connectionString"] = db_url
            changed = True

    if changed:
        config_json.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        print(f"[OK] Paperclip configuration updated (mode={target_mode}, bind={target_bind}, hosts={', '.join(new_allowed)}).")

    _ensure_unix_dirs_owned(non_root)
    return changed


def start_paperclip_server(
    paperclip_bin: Path,
    base_home: Path,
    non_root: tuple[str, str] | None,
    env: dict[str, str],
    db_url: str | None,
) -> None:
    if is_paperclip_running():
        return

    print("[INFO] Starting Paperclip server...")
    cmd = [str(paperclip_bin), "run"]

    if os.name == "nt":
        _start_windows_restricted(cmd, env, base_home)
        log_fp = None
        proc = None
    else:
        wrapped_cmd = _wrap_unix_non_root(cmd, non_root, str(base_home), db_url)
        log_fp = open(SERVER_LOG, "a", encoding="utf-8", errors="replace")
        proc = subprocess.Popen(
            wrapped_cmd,
            env=env,
            cwd=str(base_home),
            stdout=log_fp,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )

    for sec in range(1, 401):
        time.sleep(1)
        if proc is not None and proc.poll() is not None:
            if log_fp:
                log_fp.flush()
                log_fp.close()
            tail = SERVER_LOG.read_text(encoding="utf-8", errors="replace")[-3000:] if SERVER_LOG.is_file() else ""
            raise RuntimeError(f"Paperclip exited with code {proc.returncode}.\n{tail}")

        if is_paperclip_running():
            print(f"[OK] Paperclip is running after {sec}s.")
            if log_fp:
                log_fp.close()
            return

        if sec % 15 == 0:
            print(f"[INFO] Waiting for Paperclip ({sec}s)...")

    if log_fp:
        log_fp.close()
    tail = SERVER_LOG.read_text(encoding="utf-8", errors="replace")[-3000:] if SERVER_LOG.is_file() else ""
    raise RuntimeError("Paperclip API did not become available within 400 seconds.\n" + tail)


def ensure_paperclip_ready() -> tuple[Path, Path, tuple[str, str] | None, dict[str, str], str | None]:
    db_url = _ensure_system_postgresql()

    non_root = _ensure_non_root_user()
    base_home = Path(non_root[1]) if non_root else Path.home()
    instance_dir = base_home / ".paperclip" / "instances" / "default"
    config_json = instance_dir / "config.json"

    env = _clean_env(base_home, db_url)
    if non_root:
        env["USER"] = non_root[0]
        env["LOGNAME"] = non_root[0]

    print(f"[INFO] Paperclip home: {base_home}")
    _ensure_unix_dirs_owned(non_root)
    print("[OK] Paperclip and npm directory permissions verified.")

    paperclip_bin = _install_paperclip_cli(base_home, non_root, env, db_url)

    if not config_json.is_file():
        print("[INFO] Initializing Paperclip default instance (non-interactive onboard)...")
        onboard_cmd = [str(paperclip_bin), "onboard", "--yes"]

        if os.name == "nt":
            if _is_windows_admin():
                _start_windows_restricted(onboard_cmd, env, base_home)
            else:
                subprocess.Popen(onboard_cmd, env=env, cwd=str(base_home))
            for _ in range(90):
                if config_json.is_file():
                    time.sleep(2)
                    break
                time.sleep(1)
        else:
            wrapped = _wrap_unix_non_root(onboard_cmd, non_root, str(base_home), db_url)
            proc = subprocess.Popen(
                wrapped,
                env=env,
                cwd=str(base_home),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            for _ in range(90):
                if config_json.is_file():
                    time.sleep(3)
                    proc.terminate()
                    try:
                        proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                    break
                if proc.poll() is not None:
                    out, err = proc.communicate()
                    raise RuntimeError(
                        f"Paperclip onboarding failed (exit {proc.returncode}):\nSTDOUT:\n{out}\nSTDERR:\n{err}"
                    )
                time.sleep(1)

        if not config_json.is_file():
            raise RuntimeError("Onboarding timed out before creating config.json.")

        _stop_existing_paperclip()
        _ensure_unix_dirs_owned(non_root)
        print("[OK] Paperclip onboarding completed.")

    # Remove any leftover incomplete embedded db folder so Paperclip uses System PostgreSQL cleanly
    incomplete_db = instance_dir / "db"
    if db_url and incomplete_db.is_dir() and not (incomplete_db / "PG_VERSION").is_file():
        shutil.rmtree(incomplete_db, ignore_errors=True)

    bootstrap_needed = not bool(PAPERCLIP_BOARD_TOKEN)
    changed = configure_paperclip_server(config_json, non_root, db_url, bootstrap_local=bootstrap_needed)
    if is_paperclip_running() and changed:
        _stop_existing_paperclip()

    start_paperclip_server(paperclip_bin, base_home, non_root, env, db_url)
    return paperclip_bin, config_json, non_root, env, db_url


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

    return "claude-sonnet-4-6"


def normalize_list(response: Any, *keys: str) -> list[dict[str, Any]]:
    if isinstance(response, list):
        return response
    if isinstance(response, dict):
        for k in keys:
            if isinstance(response.get(k), list):
                return response[k]
        return [response] if response else []
    return []


def provision_company_and_ceo(model: str) -> None:
    companies = normalize_list(api_request(f"{PAPERCLIP_URL}/api/companies"), "companies", "data")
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
        print("[INFO] Existing FreeLLMAPI secret found.")
    else:
        new_secret = api_request(
            secrets_url,
            method="POST",
            payload={
                "name": SECRET_NAME,
                "value": UNIFIED_API_KEY,
                "description": "FreeLLMAPI unified key for Claude Code agents",
            },
        )
        secret_id = new_secret["id"]
        print("[OK] FreeLLMAPI secret stored in Paperclip.")

    agents_url = f"{PAPERCLIP_URL}/api/companies/{company_id}/agents"
    agents = normalize_list(api_request(agents_url), "agents", "data")
    existing_agent = next(
        (a for a in agents if a.get("name") == AGENT_NAME and a.get("role") == "ceo"),
        None,
    )

    if existing_agent:
        print(f"[INFO] CEO already exists (ID: {existing_agent['id']}).")
    else:
        agent_payload = {
            "name": AGENT_NAME,
            "role": "ceo",
            "title": "Chief Executive Officer",
            "reportsTo": None,
            "capabilities": "Company strategy, planning, task delegation and execution oversight.",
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


def main() -> None:
    print("\n=== PAPERCLIP CROSS-PLATFORM AUTOMATIC SETUP ===")
    load_runtime_config()
    print("[OK] FreeLLMAPI key loaded.")

    paperclip_bin, config_json, non_root, env, db_url = ensure_paperclip_ready()
    base_home = Path(non_root[1]) if non_root else Path.home()

    model = discover_model(UNIFIED_API_KEY)
    print(f"[OK] Model selected: {model}")

    # Prebuild Company, Secret, and CEO Agent automatically
    provision_company_and_ceo(model)

    # Switch to authenticated remote LAN mode if DOMAIN or PUBLIC_IP is configured
    if DOMAIN or PUBLIC_IP:
        changed = configure_paperclip_server(config_json, non_root, db_url, bootstrap_local=False)
        if changed:
            print("[INFO] Restarting Paperclip in authenticated remote mode...")
            _stop_existing_paperclip()
            start_paperclip_server(paperclip_bin, base_home, non_root, env, db_url)

    print("\n====================================")
    print("PAPERCLIP SETUP FINISHED")
    print("====================================")
    print(f"Company  : {COMPANY_NAME}")
    print(f"Database : {'System PostgreSQL (127.0.0.1:5432)' if db_url else 'Embedded PostgreSQL'}")
    print(f"Gateway  : {GATEWAY_URL}")
    print(f"Model    : {model}")
    print("Adapter  : claude_local")
    print("Secret   : Encrypted in Paperclip")
    print(f"\nOpen Paperclip: {get_paperclip_access_url()}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"\n[ERROR] {exc}", file=sys.stderr)
        sys.exit(1)
