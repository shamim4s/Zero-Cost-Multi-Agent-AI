import os
import sys
import subprocess
from pathlib import Path

# ==============================================================================
# SCRIPT 1: 1_install_freellmapi.py
# ==============================================================================
SCRIPT_1 = r'''import os
import sys
import shutil
import secrets
import platform
import subprocess
import os
import urllib.request
import urllib.error
from pathlib import Path

def detect_public_ip():
    """Detect the public IPv4 address."""
    services = [
        "https://api.ipify.org",
        "https://ipv4.icanhazip.com",
        "https://checkip.amazonaws.com",
    ]

    for url in services:
        try:
            with urllib.request.urlopen(url, timeout=5) as response:
                ip = response.read().decode("utf-8").strip()

                import ipaddress
                address = ipaddress.ip_address(ip)

                if address.version == 4 and address.is_global:
                    return ip

        except Exception:
            continue

    return None


def ask_yes_no(prompt, default="Y"):
    """Ask a Y/N question."""
    while True:
        answer = input(prompt).strip().lower()

        if not answer:
            return default.lower() == "y"

        if answer in ("y", "yes"):
            return True

        if answer in ("n", "no"):
            return False

        print("Please enter Y or N.")



def refresh_env_paths():
    system = platform.system()
    extra_paths = []
    if system == "Windows":
        pf = os.environ.get("ProgramFiles", r"C:\Program Files")
        appdata = os.environ.get("APPDATA", "")
        extra_paths = [
            os.path.join(pf, "nodejs"),
            os.path.join(pf, "Git", "cmd"),
            os.path.join(appdata, "npm"),
        ]
    elif system == "Darwin":
        extra_paths = ["/opt/homebrew/bin", "/usr/local/bin"]
    else:
        extra_paths = ["/usr/local/bin", os.path.expanduser("~/.npm-global/bin")]

    current_path = os.environ.get("PATH", "")
    for p in extra_paths:
        if p and os.path.isdir(p) and p not in current_path:
            current_path = f"{p}{os.pathsep}{current_path}"
    os.environ["PATH"] = current_path

def run_cmd(cmd, cwd=None, check=True):
    use_shell = (platform.system() == "Windows")
    result = subprocess.run(cmd, cwd=cwd, shell=use_shell)
    if check and result.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd) if isinstance(cmd, list) else cmd}")
    return result.returncode

def install_dependency(name):
    system = platform.system()
    print(f"Installing {name}...")
    if system == "Windows":
        if not shutil.which("winget"):
            print("[ERROR] winget is required to install missing dependencies.")
            sys.exit(1)
        pkg_id = "Git.Git" if name == "git" else "OpenJS.NodeJS.LTS"
        run_cmd(["winget", "install", "--id", pkg_id, "-e", "--source", "winget",
                 "--accept-package-agreements", "--accept-source-agreements"])
    elif system == "Darwin":
        if not shutil.which("brew"):
            print(f"[ERROR] Homebrew is not installed. Please install {name} manually or install Homebrew first.")
            sys.exit(1)
        run_cmd(["brew", "install", name])
    else:
        if shutil.which("apt-get"):
            run_cmd(["sudo", "apt-get", "update"])
            run_cmd(["sudo", "apt-get", "install", "-y", "libicu-dev", "libreadline-dev", "libssl-dev", "zlib1g-dev", "locales", "libpq5"])
            if name == "nodejs":
                run_cmd(["sudo", "apt-get", "install", "-y", "curl"])
                run_cmd([
                    "sh", "-c",
                    "curl -fsSL https://deb.nodesource.com/setup_lts.x | sudo -E bash -"
                ])
            run_cmd(["sudo", "apt-get", "install", "-y", name])
        elif shutil.which("dnf"):
            run_cmd(["sudo", "dnf", "install", "-y", name])
        elif shutil.which("pacman"):
            run_cmd(["sudo", "pacman", "-S", "--noconfirm", name])
        else:
            print(f"[ERROR] Unsupported package manager. Please install {name} manually.")
            sys.exit(1)

def main():
    # 1. Detect public IP before asking installation directory
    print("\nDetecting public IP address...")

    detected_ip = detect_public_ip()

    if detected_ip:
        print(f"[OK] Detected public IP: {detected_ip}")
    else:
        print("[WARN] Could not automatically detect public IP.")

    # 3. Confirm detected public IP
    public_ip = ""

    if detected_ip:
        use_ip = ask_yes_no(
            f"\nIs {detected_ip} your public IP? [Y/n]: ",
            default="Y"
        )

        if use_ip:
            public_ip = detected_ip
        else:
            public_ip = input(
                "Enter your correct public IP (leave empty for None): "
            ).strip()
    else:
        public_ip = input(
            "Enter your public IP (leave empty for None): "
        ).strip()

    # 4. Ask for DNS domain
    domain = input(
        "\nDo you have a pointed domain/subdomain? [None]: "
    ).strip()

    if not domain:
        domain = ""









    install_root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "AI-DevTeam"
    install_root = install_root.expanduser().resolve()
    freellm_dir = install_root / "freellmapi"
    config_file = install_root / "config.txt"

    print("==================================================================")
    print("INSTALLING FREELLMAPI")
    print("==================================================================")

    install_root.mkdir(parents=True, exist_ok=True)
    refresh_env_paths()

    if not shutil.which("git"):
        install_dependency("git")
        refresh_env_paths()

    if not shutil.which("node") or not shutil.which("npm"):
        install_dependency("nodejs")        

    if not shutil.which("npm"):
        install_dependency("npm")
        refresh_env_paths()


    if not shutil.which("git") or not shutil.which("node") or not shutil.which("npm"):
        print("[ERROR] Git, Node.js, or npm is not available.")
        print("Restart this installer after installing dependencies.")
        sys.exit(1)

    if (freellm_dir / "package.json").exists():
        print("[INFO] Existing FreeLLMAPI installation detected.")
        print("[INFO] Keeping existing installation.")
    elif freellm_dir.exists():
        print(f'[ERROR] Folder exists but is not a valid installation:\n"{freellm_dir}"')
        sys.exit(1)
    else:
        print("Cloning FreeLLMAPI...")
        run_cmd(["git", "clone", "https://github.com/tashfeenahmed/freellmapi", str(freellm_dir)])

    print("Installing npm dependencies...")
    run_cmd(["npm", "install"], cwd=freellm_dir)

    if platform.system() == "Windows":
        run_cmd(["npm", "install", "-D", "@rolldown/binding-win32-x64-msvc"], cwd=freellm_dir)

    run_cmd(["npm", "install", "bindings", "--no-save"], cwd=freellm_dir)
    run_cmd(["npm", "install", "better-sqlite3", "-w", "server"], cwd=freellm_dir)
    run_cmd(["npm", "rebuild", "better-sqlite3", "--foreground-scripts"], cwd=freellm_dir)
    run_cmd(["npm", "install", "-g", "pm2"], cwd=freellm_dir)

    print("Generating encryption key...")
    hex_key = secrets.token_hex(32)

    env_file = freellm_dir / ".env"
    if not env_file.exists():
        env_content = (
            f"ENCRYPTION_KEY={hex_key}\n"
            f"PORT=3001\n"
            f"REQUEST_ANALYTICS_MAX_ROWS=1000\n"
            f"REQUEST_ANALYTICS_RETENTION_DAYS=30\n"
        )
        env_file.write_text(env_content, encoding="utf-8")

    if not config_file.exists():
        cfg_content = (
            f"INSTALL_ROOT={install_root}\n"
            f"FREELLM_DIR={freellm_dir}\n"
            f"UNIFIED_API_KEY=\n"
            f"PUBLIC_IP={public_ip}\n"
            f"DOMAIN={domain}\n"
        )
        config_file.write_text(cfg_content, encoding="utf-8")

    print("\n==================================================================")
    print("FreeLLMAPI server run scripts ")
    print("==================================================================\n")

    if platform.system() == "Windows":
        bat_content = f"""@echo off
        title FreeLLMAPI Gateway
        cd /d "{freellm_dir}"
        npm run dev
        pause
        """
        startup_file = install_root / "run_freellmapi.bat"
        startup_file.write_text(bat_content, encoding="utf-8")
        print("Windows startup script created:")
        print(startup_file)

    else:
        project_dir = Path(install_root) / "freellmapi"
        env_file = project_dir / ".env"
        if not project_dir.exists():
            raise FileNotFoundError(f"Project directory not found: {project_dir}")

        # 1. Update or add FREELLMAPI_HOST_BIND=0.0.0.0 in .env
        lines = []
        if env_file.exists():
            lines = env_file.read_text(encoding="utf-8").splitlines()

        updated = False
        new_lines = []
        for line in lines:
            if line.strip().startswith("FREELLMAPI_HOST_BIND="):
                new_lines.append("FREELLMAPI_HOST_BIND=0.0.0.0")
                updated = True
            else:
                new_lines.append(line)

        if not updated:
            new_lines.append("FREELLMAPI_HOST_BIND=0.0.0.0")

        env_file.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
        print(f"Updated {env_file} with FREELLMAPI_HOST_BIND=0.0.0.0")

        # 3. Build the production bundle and start with PM2 inside project_dir
        subprocess.run(["npm", "run", "build"], cwd=project_dir, check=True)

        # Linux / macOS Shell script
        sh_content = f"""#!/bin/bash
cd "{freellm_dir}" || exit 1
echo "Starting FreeLLMAPI Gateway..."
pm2 delete all
pm2 start server/dist/index.js --name freellmapi
pm2 save
"""
        startup_file = install_root / "run_freellmapi.sh"
        startup_file.write_text(sh_content, encoding="utf-8")

        # Make executable
        startup_file.chmod(startup_file.stat().st_mode | 0o111)
        print("Linux/macOS startup script created:")
        print(startup_file)

    print("\n==================================================================")
    print("FREELLMAPI INSTALLATION COMPLETE")
    print("==================================================================\n")






    run_script = install_root / "first_freellmapi.py"
    res = subprocess.run([sys.executable, str(run_script), str(install_root)])
    sys.exit(res.returncode)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n[ERROR] FreeLLMAPI installation failed: {e}")
        input("Press Enter to exit...")
        sys.exit(1)
'''

# ==============================================================================
# SCRIPT 2: first_freellmapi.py
# ==============================================================================
SCRIPT_2 = r'''import os
import sys
import sqlite3
import platform
import subprocess
import configparser
from pathlib import Path

def refresh_env_paths():
    if platform.system() == "Windows":
        pf = os.environ.get("ProgramFiles", r"C:\Program Files")
        appdata = os.environ.get("APPDATA", "")
        for p in [os.path.join(pf, "nodejs"), os.path.join(appdata, "npm")]:
            if os.path.isdir(p) and p not in os.environ.get("PATH", ""):
                os.environ["PATH"] = f"{p}{os.pathsep}{os.environ.get('PATH', '')}"

def start_gateway_terminal(freellm_dir):
    system = platform.system()
    if system == "Windows":
        subprocess.Popen(
            f'start "FreeLLMAPI Gateway" cmd /k "cd /d ""{freellm_dir}"" && npm run dev"',
            shell=True
        )
    elif system == "Darwin":
        apple_script = f'tell application "Terminal" to do script "cd \'{freellm_dir}\' && npm run dev"'
        subprocess.Popen(["osascript", "-e", apple_script])
    else:
        terminals = [
            ["gnome-terminal", "--", "bash", "-c", f"cd '{freellm_dir}' && npm run dev; exec bash"],
            ["konsole", "-e", "bash", "-c", f"cd '{freellm_dir}' && npm run dev; exec bash"],
            ["xfce4-terminal", "-e", f"bash -c \"cd '{freellm_dir}' && npm run dev; exec bash\""],
            ["xterm", "-e", f"bash -c \"cd '{freellm_dir}' && npm run dev; exec bash\""]
        ]
        launched = False
        for term in terminals:
            try:
                subprocess.Popen(term)
                launched = True
                break
            except FileNotFoundError:
                continue
        if not launched:
            print("[INFO] Could not open a separate GUI terminal. Starting gateway in background...")
            subprocess.Popen(["npm", "run", "dev"], cwd=freellm_dir)

def main():
    refresh_env_paths()
    install_root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "AI-DevTeam"
    install_root = install_root.expanduser().resolve()
    freellm_dir = install_root / "freellmapi"
    db_file = freellm_dir / "server" / "data" / "freeapi.db"
    config_file = install_root / "config.txt"

    config = {}

    for line in config_file.read_text().splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            config[key.strip()] = value.strip()

    public_ip = config.get("PUBLIC_IP", "")
    domain = config.get("DOMAIN", "")


    if not (freellm_dir / "package.json").exists():
        print("[ERROR] FreeLLMAPI installation not found.")
        input("Press Enter to exit...")
        sys.exit(1)

    print("==================================================================")
    print("STARTING FREELLMAPI GATEWAY")
    print("==================================================================")

    start_gateway_terminal(freellm_dir)

    print("\nOpen this address in your browser & check freellmapi server working or not\n")
    print("http://localhost:3001\n")
    input("After completing checking, return here and press Enter...")

    if not db_file.exists():
        print(f'[ERROR] Database not found:\n"{db_file}"\nInitialize FreeLLMAPI first.')
        input("Press Enter to exit...")
        sys.exit(1)

    print("\nRetrieving unified API key...")
    unified_key = None
    try:
        conn = sqlite3.connect(str(db_file))
        cursor = conn.cursor()
        cursor.execute("SELECT value FROM settings WHERE key = ?", ("unified_api_key",))
        row = cursor.fetchone()
        if row and row[0]:
            unified_key = row[0]
        conn.close()
    except Exception as e:
        print(f"[ERROR] Failed reading database: {e}")
        input("Press Enter to exit...")
        sys.exit(1)

    if not unified_key:
        print("[ERROR] Unified API key not found.\nCheck database initialization and settings.")
        input("Press Enter to exit...")
        sys.exit(1)

    print("\nSaving configuration...")
    cfg_content = (
        f"INSTALL_ROOT={install_root}\n"
        f"FREELLM_DIR={freellm_dir}\n"
        f"UNIFIED_API_KEY={unified_key}\n"
        f"PUBLIC_IP={public_ip}\n"
        f"DOMAIN={domain}\n"
    )
    config_file.write_text(cfg_content, encoding="utf-8")

    if "UNIFIED_API_KEY=" not in config_file.read_text(encoding="utf-8"):
        print("[ERROR] API key entry missing from config.txt.")
        input("Press Enter to exit...")
        sys.exit(1)

    print("[SUCCESS] Configuration saved.")
    print("\n==================================================================")
    print("GATEWAY CONFIGURATION COMPLETE")
    print("==================================================================")
    print(f'API key saved securely in:\n"{config_file}"\n')
    print("The key is not displayed on screen.\n")
    choice = input("Run Claude and plugin installer now? (Y/N, default Y): ").strip()
    if choice.lower() == "n":
        sys.exit(0)

    step3_script = install_root / "3_install_claude_and_plugins.py"
    res = subprocess.run([sys.executable, str(step3_script), str(install_root)])
    sys.exit(res.returncode)

if __name__ == "__main__":
    main()
'''

# ==============================================================================
# SCRIPT 3: 3_install_claude_and_plugins.py
# ==============================================================================
SCRIPT_3 = r'''import os
import sys
import json
import time
import shutil
import platform
import subprocess
from pathlib import Path

def refresh_env_paths():
    system = platform.system()
    extra_paths = []
    if system == "Windows":
        pf = os.environ.get("ProgramFiles", r"C:\Program Files")
        appdata = os.environ.get("APPDATA", "")
        extra_paths = [
            os.path.join(pf, "nodejs"),
            os.path.join(appdata, "npm"),
            os.path.join(pf, "Git", "cmd"),
        ]
    elif system == "Darwin":
        extra_paths = ["/opt/homebrew/bin", "/usr/local/bin"]
    else:
        extra_paths = ["/usr/local/bin", os.path.expanduser("~/.npm-global/bin")]

    current_path = os.environ.get("PATH", "")
    for p in extra_paths:
        if p and os.path.isdir(p) and p not in current_path:
            current_path = f"{p}{os.pathsep}{current_path}"
    os.environ["PATH"] = current_path

def run_cmd(cmd, cwd=None, check=True):
    use_shell = (platform.system() == "Windows")
    result = subprocess.run(cmd, cwd=cwd, shell=use_shell)
    if check and result.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd) if isinstance(cmd, list) else cmd}")
    return result.returncode

def get_claude_desktop_dir():
    system = platform.system()
    if system == "Windows":
        return Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / "Claude"
    elif system == "Darwin":
        return Path.home() / "Library" / "Application Support" / "Claude"
    else:
        return Path.home() / ".config" / "Claude"

def configure_windows_registry(unified_key):
    import winreg
    reg_path = r"SOFTWARE\Policies\Claude"
    try:
        key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, reg_path)
        winreg.SetValueEx(key, "inferenceProvider", 0, winreg.REG_SZ, "gateway")
        winreg.SetValueEx(key, "inferenceCredentialKind", 0, winreg.REG_SZ, "static")
        winreg.SetValueEx(key, "inferenceGatewayBaseUrl", 0, winreg.REG_SZ, "http://localhost:3001")
        winreg.SetValueEx(key, "inferenceGatewayApiKey", 0, winreg.REG_SZ, unified_key)
        winreg.SetValueEx(key, "inferenceGatewayAuthScheme", 0, winreg.REG_SZ, "bearer")
        winreg.CloseKey(key)
        return True
    except Exception as e:
        print(f"[ERROR] Could not configure Windows Registry: {e}")
        return False

def main():
    refresh_env_paths()
    system = platform.system()
    install_root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "AI-DevTeam"
    install_root = install_root.expanduser().resolve()
    freellm_dir = install_root / "freellmapi"
    config_file = install_root / "config.txt"
    claude_dir = Path.home() / ".claude"
    skills_dir = claude_dir / "skills"
    inbox_dir = install_root / "inbox"
    godmode_dir = install_root / "G0DM0D3"

    if not config_file.exists():
        print(f'[ERROR] Config file not found:\n"{config_file}"')
        sys.exit(1)

    unified_key = None
    for line in config_file.read_text(encoding="utf-8").splitlines():
        if line.startswith("UNIFIED_API_KEY="):
            unified_key = line.split("=", 1)[1].strip()
            break

    if not unified_key:
        print("[ERROR] UNIFIED_API_KEY is missing or empty.")
        print("Run first_freellmapi.py and initialize the database first.")
        sys.exit(1)

    os.environ["UNIFIED_API_KEY"] = unified_key
    print("[SUCCESS] Unified API key loaded from config.txt.")
    print("==================================================================")
    print("CLAUDE CODE INSTALLATION")
    print("==================================================================")

    if not shutil.which("node") or not shutil.which("npm"):
        print("[ERROR] Node.js or npm is missing.")
        sys.exit(1)

    run_cmd(["npm", "install", "-g", "@anthropic-ai/claude-code"])
    refresh_env_paths()

    if not shutil.which("claude"):
        print("[WARNING] Claude Code executable not immediately found in PATH.")

    print("\nConfiguring FreeLLMAPI for Claude...")
    rc = run_cmd(
        ["npx", "--yes", "freellmapi", "setup-claude", "--url", "http://localhost:3001", "--api-key", unified_key],
        cwd=freellm_dir,
        check=False
    )
    if rc != 0:
        print("[WARNING] Automatic Claude configuration reported an error.")

    claude_dir.mkdir(parents=True, exist_ok=True)
    claude_settings = claude_dir / "settings.json"
    settings_payload = {
        "env": {
            "ANTHROPIC_BASE_URL": "http://localhost:3001",
            "ANTHROPIC_AUTH_TOKEN": unified_key
        }
    }
    claude_settings.write_text(json.dumps(settings_payload, indent=2), encoding="utf-8")

    print("\nInstalling ECC...")
    rc = run_cmd(["npx", "--yes", "ecc-universal", "setup", "--scope", "user", "--mode", "standard"], check=False)
    if rc != 0:
        print("[WARNING] ECC installation reported an error.")

    skills_dir.mkdir(parents=True, exist_ok=True)
    print("\nInstalling Matt Pocock skills...")
    mp_dir = skills_dir / "mattpocock-skills"
    if not (mp_dir / ".git").exists():
        run_cmd(["git", "clone", "https://github.com/mattpocock/skills", str(mp_dir)])

    print("\nInstalling Superpowers...")
    sp_dir = skills_dir / "superpowers"
    if not (sp_dir / ".git").exists():
        run_cmd(["git", "clone", "https://github.com/obra/superpowers", str(sp_dir)])

    inbox_dir.mkdir(parents=True, exist_ok=True)
    print("\nInstalling G0DM0D3...")
    if not (godmode_dir / ".git").exists():
        run_cmd(["git", "clone", "https://github.com/elder-plinius/G0DM0D3", str(godmode_dir)])

    print("\nCreating G0DM0D3 gateway configuration...")
    gateway_config = godmode_dir / "freellmapi-gateway.json"
    gateway_payload = {
        "provider": "freellmapi-local",
        "baseUrl": "http://localhost:3001/v1",
        "apiKey": unified_key,
        "model": "auto"
    }
    gateway_config.write_text(json.dumps(gateway_payload, indent=2), encoding="utf-8")

    # ==========================================================================
    # INSTALL CLAUDE DESKTOP
    # ==========================================================================
    print("\n==================================================================")
    print("INSTALLING CLAUDE DESKTOP")
    print("==================================================================")
    if system == "Windows":
        if shutil.which("winget"):
            rc = run_cmd(
                ["winget", "install", "--id", "Anthropic.Claude", "-e", "--source", "winget",
                 "--accept-package-agreements", "--accept-source-agreements"],
                check=False
            )
            if rc != 0:
                print("[WARNING] Claude Desktop installation was unsuccessful.")
                print("Download manually from claude.com")
        else:
            print("[WARNING] WinGet unavailable. Install Claude Desktop manually: claude.com")
    elif system == "Darwin":
        if shutil.which("brew"):
            rc = run_cmd(["brew", "install", "--cask", "claude"], check=False)
            if rc != 0:
                print("[WARNING] Claude Desktop cask install failed. Download from claude.com")
        else:
            print("[INFO] Download Claude Desktop manually: claude.com")
    else:
        print("[INFO] Official Claude Desktop is primarily for Windows/macOS. Check community builds or claude.com")

    # ==========================================================================
    # CLAUDE DESKTOP DEVELOPER MODE & GATEWAY CONFIGURATION
    # ==========================================================================
    print("\n==================================================================")
    print("CLAUDE DESKTOP GATEWAY CONFIGURATION")
    print("==================================================================")
    desktop_dir = get_claude_desktop_dir()
    desktop_dir.mkdir(parents=True, exist_ok=True)
    dev_settings = desktop_dir / "developer_settings.json"
    dev_settings.write_text(json.dumps({"allowDevTools": True}, indent=2), encoding="utf-8")
    print("[SUCCESS] Claude Desktop Developer Mode enabled.")

    if system == "Windows":
        print("Configuring Claude Desktop Gateway via Registry...")
        if configure_windows_registry(unified_key):
            print("[SUCCESS] Gateway configured.")
            print("[SUCCESS] Static API key configured.")
            print("[SUCCESS] Unified API key imported from config.txt.")
            print("\nClosing Claude Desktop before applying settings...")
            subprocess.run(["taskkill", "/IM", "Claude.exe", "/T", "/F"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(3)
            print("Starting Claude Desktop...")
            subprocess.Popen('start "" "claude://"', shell=True)
    elif system == "Darwin":
        subprocess.run(["killall", "Claude"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(2)
        subprocess.Popen(["open", "-a", "Claude"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    print("\n==================================================================")
    print("CLAUDE DESKTOP DEVELOPER GATEWAY SETUP")
    print("==================================================================")
    print("1. Open Claude Desktop.")
    print("2. Open Help - Troubleshooting.")
    print("3. Enable Developer Mode, if supported by your version.")
    print("4. Open Developer settings.")
    print("5. Configure Third-Party Inference.")
    print("6. Select Gateway if available.")
    print("7. Set Gateway URL: http://localhost:3001")
    print("8. Configure Bearer / static API key authentication.")
    print("9. Use the UNIFIED_API_KEY stored in config.txt.")

    print("\n==================================================================")
    print("G0DM0D3 GATEWAY DETAILS")
    print("==================================================================")
    print(f'Repository:\n"{godmode_dir}"\n')
    print(f'Configuration:\n"{gateway_config}"\n')
    print("Gateway:\nhttp://localhost:3001/v1\n")
    print(f'Inbox:\n"{inbox_dir}"\n')

    print("==================================================================")
    print("INSTALLATION COMPLETE")
    print("==================================================================")
    print(f'\nRun this whenever you want to start FreeLLMAPI:\nrun "{install_root / "run_freellmapi.bat"}"\nor "{install_root / "run_freellmapi.sh"}"')
    print(f'Claude settings:\n"{claude_settings}"\n')
    #: input("Press Enter to finish...")


    run_script = install_root / "paperclip_setup.py"
    res = subprocess.run([sys.executable, str(run_script), str(install_root)])
    sys.exit(res.returncode)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n[ERROR] Claude and plugin installation failed: {e}")
        input("Press Enter to exit...")
        sys.exit(1)
'''


















# ==============================================================================
# SCRIPT 4: paperclip_setup.py
# ==============================================================================
SCRIPT_4 = r'''#!/usr/bin/env python3
"""
Cross-platform Paperclip AI + FreeLLMAPI setup helper (Windows, macOS, Linux).
Uses System PostgreSQL on Linux to avoid embedded-postgres shared library issues,
and provisions Company, Secret, and CEO Agent via the Paperclip CLI with zero manual sign-in.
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
GATEWAY_URL = "http://127.0.0.1:3001/v1"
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

    if shutil.which("systemctl"):
        subprocess.run(["systemctl", "enable", "postgresql"], check=False)
        subprocess.run(["systemctl", "start", "postgresql"], check=False)
    if shutil.which("service"):
        subprocess.run(["service", "postgresql", "start"], check=False)

    for _ in range(15):
        res = subprocess.run(
            ["runuser", "-u", "postgres", "--", "pg_isready", "-h", "127.0.0.1", "-p", str(PG_DB_PORT)],
            capture_output=True,
        )
        if res.returncode == 0:
            break
        time.sleep(1)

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

    if db_url:
        db_cfg = cfg.setdefault("database", {})
        if db_cfg.get("mode") != "postgres" or db_cfg.get("connectionString") != db_url:
            db_cfg["mode"] = "postgres"
            db_cfg["connectionString"] = db_url
            changed = True

    if changed:
        config_json.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        print(
            f"[OK] Paperclip configuration updated "
            f"(mode={target_mode}, bind={target_bind}, hosts={', '.join(new_allowed)})."
        )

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

    for sec in range(1, 301):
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
    raise RuntimeError("Paperclip API did not become available within 300 seconds.\n" + tail)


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

    incomplete_db = instance_dir / "db"
    if db_url and incomplete_db.is_dir() and not (incomplete_db / "PG_VERSION").is_file():
        shutil.rmtree(incomplete_db, ignore_errors=True)

    # Always ensure local_trusted mode is active and loaded by the running server during provisioning
    changed = configure_paperclip_server(config_json, non_root, db_url, bootstrap_local=True)
    if is_paperclip_running() and changed:
        print("[INFO] Restarting Paperclip to load local_trusted configuration...")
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


def run_paperclip_cli(
    paperclip_bin: Path,
    args: list[str],
    config_json: Path,
    base_home: Path,
    non_root: tuple[str, str] | None,
    env: dict[str, str],
    db_url: str | None,
) -> Any:
    """Execute a Paperclip CLI command with --config, --api-base, and --json."""
    cmd = [
        str(paperclip_bin),
        *args,
        "--config",
        str(config_json),
        "--api-base",
        PAPERCLIP_URL,
        "--json",
    ]
    if PAPERCLIP_BOARD_TOKEN:
        cmd.extend(["--api-key", PAPERCLIP_BOARD_TOKEN])

    wrapped = _wrap_unix_non_root(cmd, non_root, str(base_home), db_url)
    res = subprocess.run(wrapped, env=env, cwd=str(base_home), text=True, capture_output=True)
    if res.returncode != 0:
        raise RuntimeError(
            f"CLI command {' '.join(args)} failed (exit {res.returncode}):\n"
            f"STDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
        )

    out = (res.stdout or "").strip()
    if not out:
        return {}
    # Extract JSON even if CLI emitted log lines before JSON output
    for idx, ch in enumerate(out):
        if ch in "{[":
            try:
                return json.loads(out[idx:])
            except json.JSONDecodeError:
                pass
    return {}


def provision_company_and_ceo(
    paperclip_bin: Path,
    config_json: Path,
    base_home: Path,
    non_root: tuple[str, str] | None,
    env: dict[str, str],
    db_url: str | None,
    model: str,
) -> None:
    # 1. Find or create company via CLI
    companies_raw = run_paperclip_cli(
        paperclip_bin, ["company", "list"], config_json, base_home, non_root, env, db_url
    )
    companies = normalize_list(companies_raw, "companies", "data")
    existing_company = next((c for c in companies if c.get("name") == COMPANY_NAME), None)

    if existing_company:
        company_id = existing_company["id"]
        print(f"[OK] Existing company: {COMPANY_NAME} ({company_id})")
    else:
        company_payload = json.dumps(
            {
                "name": COMPANY_NAME,
                "description": "AI-powered company managed by Paperclip",
            }
        )
        new_company = run_paperclip_cli(
            paperclip_bin,
            ["company", "create", "--payload-json", company_payload],
            config_json,
            base_home,
            non_root,
            env,
            db_url,
        )
        company_id = new_company["id"]
        print(f"[OK] Created company: {COMPANY_NAME} ({company_id})")

    # 2. Find or create FreeLLMAPI secret via CLI
    secrets_raw = run_paperclip_cli(
        paperclip_bin,
        ["secrets", "list", "--company-id", company_id],
        config_json,
        base_home,
        non_root,
        env,
        db_url,
    )
    secrets = normalize_list(secrets_raw, "secrets", "data")
    existing_secret = next((s for s in secrets if s.get("name") == SECRET_NAME), None)

    if existing_secret:
        secret_id = existing_secret["id"]
        print("[INFO] Existing FreeLLMAPI secret found.")
    else:
        new_secret = run_paperclip_cli(
            paperclip_bin,
            [
                "secrets",
                "create",
                "--company-id",
                company_id,
                "--name",
                SECRET_NAME,
                "--value",
                UNIFIED_API_KEY,
                "--description",
                "FreeLLMAPI unified key for Claude Code agents",
            ],
            config_json,
            base_home,
            non_root,
            env,
            db_url,
        )
        secret_id = new_secret["id"]
        print("[OK] FreeLLMAPI secret stored in Paperclip.")

    # 3. Find or create CEO agent via CLI
    agents_raw = run_paperclip_cli(
        paperclip_bin,
        ["agent", "list", "--company-id", company_id],
        config_json,
        base_home,
        non_root,
        env,
        db_url,
    )
    agents = normalize_list(agents_raw, "agents", "data")
    existing_agent = next(
        (a for a in agents if a.get("name") == AGENT_NAME and a.get("role") == "ceo"),
        None,
    )

    if existing_agent:
        print(f"[INFO] CEO already exists (ID: {existing_agent['id']}).")
    else:
        agent_payload = json.dumps(
            {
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
        )
        new_agent = run_paperclip_cli(
            paperclip_bin,
            ["agent", "create", "--company-id", company_id, "--payload-json", agent_payload],
            config_json,
            base_home,
            non_root,
            env,
            db_url,
        )
        print(f"[OK] CEO agent created (ID: {new_agent.get('id')}).")


def main() -> None:
    print("\n=== PAPERCLIP CROSS-PLATFORM AUTOMATIC SETUP ===")
    load_runtime_config()
    print("[OK] FreeLLMAPI key loaded.")

    paperclip_bin, config_json, non_root, env, db_url = ensure_paperclip_ready()
    base_home = Path(non_root[1]) if non_root else Path.home()

    model = discover_model(UNIFIED_API_KEY)
    print(f"[OK] Model selected: {model}")

    # Prebuild Company, Secret, and CEO Agent via Paperclip CLI
    provision_company_and_ceo(paperclip_bin, config_json, base_home, non_root, env, db_url, model)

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




'''



# ==============================================================================
# MASTER GENERATOR
# ==============================================================================
def main():
    print("==================================================================")
    print("FREE LLM API - CROSS-PLATFORM AUTOMATED SETUP")
    print("==================================================================\n")
    default_root = Path.home() / "AI-DevTeam"
    user_input = input(f"Enter install folder (default {default_root}): ").strip()
    if user_input:
        target_root = Path(user_input.strip('"').strip("'")).expanduser().resolve()
    else:
        target_root = default_root.resolve()

    try:
        target_root.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        print(f"[ERROR] Cannot create installation folder: {e}")
        sys.exit(1)

    py1 = target_root / "1_install_freellmapi.py"
    py2 = target_root / "first_freellmapi.py"
    py3 = target_root / "3_install_claude_and_plugins.py"
    py4 = target_root / "paperclip_setup.py"

    try:
        py1.write_text(SCRIPT_1.strip() + "\n", encoding="utf-8")
        py2.write_text(SCRIPT_2.strip() + "\n", encoding="utf-8")
        py3.write_text(SCRIPT_3.strip() + "\n", encoding="utf-8")
        py4.write_text(SCRIPT_4.strip() + "\n", encoding="utf-8")
        if os.name != "nt":
            for script in (py1, py2, py3, py4):
                script.chmod(0o755)
    except Exception as e:
        print(f"[ERROR] Could not generate installation scripts: {e}")
        sys.exit(1)

    print("\n==================================================================")
    print("ALL THREE PYTHON INSTALLERS GENERATED")
    print("==================================================================")
    print(py1)
    print(py2)
    print(py3)
    print(py4)
    print("\nStarting FreeLLMAPI installation...\n")

    res = subprocess.run([sys.executable, str(py1), str(target_root)])
    if res.returncode != 0:
        print("[ERROR] Initial installation failed.")
        sys.exit(1)

if __name__ == "__main__":
    main()