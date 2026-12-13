#!/usr/bin/env bash
set -e

echo "=================================================================="
echo "CHECKING PYTHON INSTALLATION (LINUX)"
echo "=================================================================="

if ! command -v python3 >/dev/null 2>&1; then
    echo "Installing Python 3..."
    if command -v apt-get >/dev/null 2>&1; then
        sudo apt-get update && sudo apt-get install -y python3 python3-pip python3-venv
    elif command -v dnf >/dev/null 2>&1; then
        sudo dnf install -y python3 python3-pip
    elif command -v yum >/dev/null 2>&1; then
        sudo yum install -y python3 python3-pip
    elif command -v pacman >/dev/null 2>&1; then
        sudo pacman -Sy --noconfirm python python-pip
    elif command -v zypper >/dev/null 2>&1; then
        sudo zypper install -y python3 python3-pip
    else
        echo "[ERROR] Unsupported package manager. Please install python3 manually."
        exit 1
    fi
fi

# Ensure ~/.local/bin is in PATH
export PATH="$HOME/.local/bin:/usr/local/bin:$PATH"
for rc in "$HOME/.bashrc" "$HOME/.profile"; do
    if [ -f "$rc" ] && ! grep -q 'export PATH="$HOME/.local/bin:' "$rc"; then
        echo 'export PATH="$HOME/.local/bin:/usr/local/bin:$PATH"' >> "$rc"
    fi
done

echo "[SUCCESS] Python $(python3 --version) is ready. Launching setup..."
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

URL="https://raw.githubusercontent.com/shamim4s/Zero-Cost-Multi-Agent-AI/refs/heads/master/start-setup.bat"
OUTPUT="$SCRIPT_DIR/setup.py"

if curl -fsSL "$URL" -o "$OUTPUT"; then
    echo "Successfully saved to $OUTPUT"
else
    echo "Failed to download from $URL" >&2
    exit 1
fi

python3 "$SCRIPT_DIR/setup.py"
