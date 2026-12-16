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