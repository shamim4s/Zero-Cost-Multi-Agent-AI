#!/usr/bin/env python3
"""
Cross-platform Paperclip AI setup helper for Windows, macOS, and Linux.

- Reads UNIFIED_API_KEY from config.txt beside this script.
- Drops root privileges on Linux/macOS when invoked via sudo (using SUDO_USER).
- On elevated Windows, launches Paperclip onboarding in a separate non-elevated
  cmd.exe via explorer.exe so embedded PostgreSQL does not run as Administrator.
- Seeds ~/.paperclip/instances/default/.env with gateway URL & UNIFIED_API_KEY.
- Probes local Paperclip API (/api/health and /api/companies) after startup.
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

HERE = Path(__file__).resolve().parent
CONFIG_FILE = HERE / "config.txt"

DEFAULT_GATEWAY = "http://127.0.0.1:3001/v1"
DEFAULT_PORT = "3100"

PAPERCLIP_PACKAGE = "paperclipai"
PAPERCLIP_ARGS = ["-y", PAPERCLIP_PACKAGE, "onboard", "--yes"]


def read_unified_api_key() -> str:
    """Read only UNIFIED_API_KEY from an existing config.txt."""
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
        "Install Node.js LTS from https://nodejs.org/ and reopen the terminal."
    )


def _is_windows_admin() -> bool:
    if os.name != "nt":
        return False
    try:
        import ctypes

        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def _drop_privileges_if_sudo() -> None:
    """On Linux/macOS, if running under sudo with SUDO_USER, drop to that user."""
    if os.name == "nt" or not hasattr(os, "geteuid") or os.geteuid() != 0:
        return

    try:
        import pwd
    except ImportError:
        return

    sudo_user = os.environ.get("SUDO_USER")
    if sudo_user and sudo_user != "root":
        pw = pwd.getpwnam(sudo_user)
        os.environ["HOME"] = pw.pw_dir
        os.environ["USER"] = pw.pw_name
        os.environ["LOGNAME"] = pw.pw_name
        if hasattr(os, "initgroups"):
            os.initgroups(pw.pw_name, pw.pw_gid)
        os.setgid(pw.pw_gid)
        os.setuid(pw.pw_uid)
        print(f"Dropped root privileges to non-root user '{sudo_user}'.")
    else:
        print(
            "Warning: Running as root without SUDO_USER. Embedded PostgreSQL may "
            "refuse to start as root; run as a normal user if onboarding fails."
        )


def build_gateway_env(api_key: str, gateway: str, port: str) -> dict[str, str]:
    anthropic_base = gateway[:-3] if gateway.endswith("/v1") else gateway
    env = os.environ.copy()
    env["UNIFIED_API_KEY"] = api_key
    env["OPENAI_API_KEY"] = api_key
    env["OPENAI_BASE_URL"] = gateway
    env["OPENAI_API_BASE"] = gateway
    env["ANTHROPIC_API_KEY"] = api_key
    env["ANTHROPIC_BASE_URL"] = anthropic_base
    env["PAPERCLIP_PORT"] = port
    return env


def write_instance_env(api_key: str, gateway: str, port: str) -> Path:
    """Seed ~/.paperclip/instances/default/.env with gateway and unified key."""
    instance_dir = Path.home() / ".paperclip" / "instances" / "default"
    instance_dir.mkdir(parents=True, exist_ok=True)
    env_path = instance_dir / ".env"

    managed_keys = {
        "UNIFIED_API_KEY",
        "OPENAI_API_KEY",
        "OPENAI_BASE_URL",
        "OPENAI_API_BASE",
        "ANTHROPIC_API_KEY",
        "ANTHROPIC_BASE_URL",
        "PAPERCLIP_PORT",
    }

    existing_lines: list[str] = []
    if env_path.is_file():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if "=" in stripped and not stripped.startswith("#"):
                k = stripped.split("=", 1)[0].strip()
                if k in managed_keys:
                    continue
            existing_lines.append(line)

    anthropic_base = gateway[:-3] if gateway.endswith("/v1") else gateway
    new_entries = [
        f"UNIFIED_API_KEY={api_key}",
        f"OPENAI_API_KEY={api_key}",
        f"OPENAI_BASE_URL={gateway}",
        f"OPENAI_API_BASE={gateway}",
        f"ANTHROPIC_API_KEY={api_key}",
        f"ANTHROPIC_BASE_URL={anthropic_base}",
        f"PAPERCLIP_PORT={port}",
    ]

    merged = [ln for ln in existing_lines if ln.strip() != ""] + new_entries
    env_path.write_text("\n".join(merged) + "\n", encoding="utf-8")
    return env_path


def _run_windows_non_admin_cmd(npx: str, args: list[str], env: dict[str, str]) -> int:
    """
    Launch a separate non-elevated cmd.exe via explorer.exe to run Paperclip
    onboarding without Administrator privileges, writing an exit code marker
    so the admin parent script knows when it finishes.
    """
    state_dir = HERE / ".paperclip_runner_state"
    state_dir.mkdir(parents=True, exist_ok=True)
    runner_bat = state_dir / "run_non_admin_onboard.bat"
    exit_file = state_dir / "onboard_exit.txt"
    log_file = state_dir / "onboard_log.txt"

    for p in (exit_file, log_file):
        if p.exists():
            p.unlink()

    npx_cmd_str = subprocess.list2cmdline([npx, *args])
    bat_lines = [
        "@echo off",
        f'cd /d "{HERE}"',
        f'set "UNIFIED_API_KEY={env["UNIFIED_API_KEY"]}"',
        f'set "OPENAI_API_KEY={env["OPENAI_API_KEY"]}"',
        f'set "OPENAI_BASE_URL={env["OPENAI_BASE_URL"]}"',
        f'set "OPENAI_API_BASE={env["OPENAI_API_BASE"]}"',
        f'set "ANTHROPIC_API_KEY={env["ANTHROPIC_API_KEY"]}"',
        f'set "ANTHROPIC_BASE_URL={env["ANTHROPIC_BASE_URL"]}"',
        f'set "PAPERCLIP_PORT={env["PAPERCLIP_PORT"]}"',
        f'{npx_cmd_str} > "{log_file}" 2>&1',
        "set \"RC=%ERRORLEVEL%\"",
        f'echo %RC%> "{exit_file}"',
        "exit /b %RC%",
    ]
    runner_bat.write_text("\r\n".join(bat_lines) + "\r\n", encoding="utf-8")
    subprocess.Popen(["explorer.exe", str(runner_bat)])

    print(
        "Opened a separate non-elevated command window for Paperclip onboarding.\n"
        f"Streaming log from: {log_file}"
    )

    last_pos = 0
    while not exit_file.exists():
        if log_file.exists():
            with log_file.open("r", encoding="utf-8", errors="replace") as fh:
                fh.seek(last_pos)
                chunk = fh.read()
                if chunk:
                    print(chunk, end="", flush=True)
                    last_pos = fh.tell()
        time.sleep(1.0)

    if log_file.exists():
        with log_file.open("r", encoding="utf-8", errors="replace") as fh:
            fh.seek(last_pos)
            rem = fh.read()
            if rem:
                print(rem, end="", flush=True)

    try:
        return int(exit_file.read_text(encoding="utf-8").strip())
    except ValueError:
        return 1


def run_npx_onboarding(env: dict[str, str]) -> None:
    npx = find_command("npx.cmd", "npx") if os.name == "nt" else find_command("npx")

    if os.name == "nt":
        if _is_windows_admin():
            return_code = _run_windows_non_admin_cmd(npx, PAPERCLIP_ARGS, env)
        else:
            command = subprocess.list2cmdline([npx, *PAPERCLIP_ARGS])
            return_code = subprocess.run(command, env=env, shell=True, cwd=HERE).returncode
    else:
        return_code = subprocess.run(
            [npx, *PAPERCLIP_ARGS], env=env, cwd=HERE
        ).returncode

    if return_code != 0:
        raise RuntimeError(
            f"Paperclip onboarding exited with code {return_code}. "
            "Check the logs above and confirm Node.js/npm/npx are installed."
        )


def _http_get_json(url: str, timeout: float = 2.0) -> tuple[int | None, object | None]:
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            try:
                return resp.status, json.loads(raw)
            except json.JSONDecodeError:
                return resp.status, raw
    except urllib.error.HTTPError as err:
        return err.code, None
    except Exception:
        return None, None


def inspect_running_paperclip(port: str, gateway: str) -> None:
    base_url = f"http://127.0.0.1:{port}"
    status, health = _http_get_json(f"{base_url}/api/health", timeout=2.0)
    if status is None:
        print(
            f"\nPaperclip server is not currently listening on {base_url}.\n"
            "Start it (e.g. `npx paperclipai run`) and open the UI if prompted to\n"
            f"complete model connection with gateway {gateway} and your UNIFIED_API_KEY."
        )
        return

    print(f"\nPaperclip API reachable at {base_url} (/api/health -> HTTP {status})")
    if isinstance(health, dict):
        print("Health response:", health)

    comp_status, companies = _http_get_json(f"{base_url}/api/companies", timeout=2.0)
    if comp_status == 200 and isinstance(companies, list):
        print(f"Existing companies count: {len(companies)}")
        if len(companies) == 0:
            print(
                "No company exists yet in Paperclip. Complete the browser wizard at "
                f"{base_url} using 'Use API key instead' with gateway {gateway} "
                "and your UNIFIED_API_KEY."
            )
    elif comp_status is not None:
        print(f"/api/companies returned HTTP {comp_status} (auth/onboarding may still be active).")


def main() -> int:
    print("=== Official Paperclip AI setup ===")
    api_key = read_unified_api_key()
    env_file = write_instance_env(api_key, DEFAULT_GATEWAY, DEFAULT_PORT)

    print("Loaded UNIFIED_API_KEY from config.txt (hidden).")
    print(f"Seeded instance env: {env_file}")
    print(f"AI gateway: {DEFAULT_GATEWAY}")
    print(f"Paperclip port: {DEFAULT_PORT}")

    node = find_command("node", "node.exe")
    npm = find_command("npm.cmd", "npm") if os.name == "nt" else find_command("npm")
    find_command("npx.cmd", "npx") if os.name == "nt" else find_command("npx")

    print("Node:", subprocess.check_output([node, "--version"], text=True).strip())
    if os.name == "nt":
        npm_version = subprocess.check_output(
            f'"{npm}" --version', text=True, shell=True, cwd=HERE
        ).strip()
    else:
        npm_version = subprocess.check_output([npm, "--version"], text=True, cwd=HERE).strip()
    print("npm:", npm_version)

    _drop_privileges_if_sudo()
    env = build_gateway_env(api_key, DEFAULT_GATEWAY, DEFAULT_PORT)

    print("\nRunning non-interactive Paperclip onboarding (--yes)...")
    run_npx_onboarding(env)
    write_instance_env(api_key, DEFAULT_GATEWAY, DEFAULT_PORT)

    inspect_running_paperclip(DEFAULT_PORT, DEFAULT_GATEWAY)
    print("\nSetup script finished.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nCancelled.")
        raise SystemExit(130)
    except Exception as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)


# npx paperclipai run