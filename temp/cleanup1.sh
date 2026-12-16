#!/bin/bash

# Ensure script is run as root
if [ "$EUID" -ne 0 ]; then
  echo "Please run as root (use: sudo ./cleanup.sh)"
  exit 1
fi

echo "=== 1. Stopping and Removing PM2 ==="
if command -v pm2 &> /dev/null; then
    pm2 kill
    pm2 unstartup systemd
    npm uninstall -g pm2
fi
rm -rf ~/.pm2 /root/.pm2

echo "=== 2. Removing Claude CLI & Claude Desktop ==="
# Remove Claude Code CLI (global npm or local binary)
if command -v npm &> /dev/null; then
    npm uninstall -g @anthropic-ai/claude-code
fi
rm -f /usr/local/bin/claude ~/.local/bin/claude
rm -rf ~/.claude ~/.config/claude

# Remove Claude Desktop (if installed via .deb, AppImage, or Snap)
apt-get purge -y claude-desktop 2>/dev/null || true
snap remove claude-desktop 2>/dev/null || true
rm -rf ~/.config/Claude /root/.config/Claude

echo "=== 3. Removing FreeLLMAPI & g0dm0de ==="
# Stop running processes if any
pkill -f freellmapi 2>/dev/null || true
pkill -f g0dm0de 2>/dev/null || true

# Remove global npm/pip packages if installed that way
if command -v npm &> /dev/null; then
    npm uninstall -g freellmapi g0dm0de 2>/dev/null || true
fi
if command -v pip3 &> /dev/null; then
    pip3 uninstall -y freellmapi g0dm0de 2>/dev/null || true
fi

# Remove custom binaries/aliases/folders
rm -f /usr/local/bin/freellmapi /usr/local/bin/g0dm0de
rm -f ~/.local/bin/freellmapi ~/.local/bin/g0dm0de
rm -rf ~/.freellmapi /root/.freellmapi ~/.g0dm0de /root/.g0dm0de

echo "=== 4. Removing Node.js and NPM ==="
apt-get purge -y nodejs npm
apt-get autoremove -y
rm -rf /usr/local/bin/npm /usr/local/bin/npx /usr/local/bin/node
rm -rf /usr/local/lib/node_modules
rm -rf ~/.npm ~/.nvm /root/.npm /root/.nvm

echo "=== 5. Cleaning User Python Tools (Preserving System Python) ==="
# NOTE: Purging Ubuntu's system python3 will break apt and the OS.
# Instead, this removes pip, caches, and user-installed packages.
apt-get purge -y python3-pip python3-venv
rm -rf ~/.local/lib/python* /root/.local/lib/python*
rm -rf ~/.cache/pip /root/.cache/pip

echo "=== 6. Removing Git ==="
apt-get purge -y git git-man
rm -f ~/.gitconfig /root/.gitconfig

echo "=== 7. Removing /root/AI-DevTeam/ Completely ==="
rm -rf /root/AI-DevTeam/

echo "=== 8. Final System Cleanup ==="
apt-get autoremove -y
apt-get clean

echo "=== Cleanup Complete! ==="
