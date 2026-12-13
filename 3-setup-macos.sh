#!/usr/bin/env bash
set -e

echo "=================================================================="
echo "CHECKING PYTHON INSTALLATION (MACOS)"
echo "=================================================================="

# Add Homebrew paths for Apple Silicon and Intel
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

if ! command -v python3 >/dev/null 2>&1; then
    if ! command -v brew >/dev/null 2>&1; then
        echo "Installing Homebrew..."
        /bin/bash -c "$(curl -fsSL https://githubusercontent.com)"
        export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
    fi
    echo "Installing Python 3 via Homebrew..."
    brew install python
fi

# Persist PATH in ~/.zshrc
ZSHRC="$HOME/.zshrc"
touch "$ZSHRC"
if ! grep -q '/opt/homebrew/bin' "$ZSHRC"; then
    echo 'export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"' >> "$ZSHRC"
fi

echo "[SUCCESS] $(python3 --version) is ready. Launching setup..."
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
