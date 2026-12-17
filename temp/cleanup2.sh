#!/usr/bin/env bash
set -u

echo "=== STARTING FULL CLEANUP (Paperclip, FreeLLMAPI, Claude) ==="

# 1. Stop and disable any systemd services if present
for svc in paperclip paperclipai freellmapi claude; do
    if systemctl list-unit-files | grep -qi "^${svc}"; then
        echo "[INFO] Stopping systemd service: $svc"
        systemctl stop "$svc" 2>/dev/null || true
        systemctl disable "$svc" 2>/dev/null || true
        rm -f "/etc/systemd/system/${svc}"*.service
    fi
done
systemctl daemon-reload 2>/dev/null || true

# 2. Stop PM2 processes if PM2 is installed
if command -v pm2 >/dev/null 2>&1; then
    echo "[INFO] Cleaning PM2 processes..."
    pm2 delete all 2>/dev/null || true
    pm2 kill 2>/dev/null || true
fi

# 3. Kill all processes listening on ports 3000-3100 and 5100-5500
echo "[INFO] Killing processes on ports 3000-3100 and 5100-5500..."
kill_port_range() {
    local start_port=$1
    local end_port=$2
    for port in $(seq "$start_port" "$end_port"); do
        if command -v fuser >/dev/null 2>&1; then
            fuser -k -9 "${port}/tcp" 2>/dev/null || true
        fi
        if command -v lsof >/dev/null 2>&1; then
            pids=$(lsof -tiTCP:"$port" -sTCP:LISTEN 2>/dev/null || true)
            if [ -n "$pids" ]; then
                kill -9 $pids 2>/dev/null || true
            fi
        fi
        if command -v ss >/dev/null 2>&1; then
            pids=$(ss -tulpn "sport = :$port" 2>/dev/null | grep -oP 'pid=\K[0-9]+' || true)
            if [ -n "$pids" ]; then
                kill -9 $pids 2>/dev/null || true
            fi
        fi
    done
}

kill_port_range 3000 3100
kill_port_range 5100 5500

# 4. Kill remaining Paperclip, FreeLLMAPI, Claude, and embedded Postgres processes
echo "[INFO] Killing remaining Paperclip / FreeLLMAPI / Claude processes..."
for pattern in "paperclip" "paperclipai" "freellmapi" "claude" "postgres.*54329"; do
    pkill -9 -f "$pattern" 2>/dev/null || true
done

# 5. Remove global npm packages and caches for paperclipai & claude-code
if command -v npm >/dev/null 2>&1; then
    echo "[INFO] Uninstalling global npm packages..."
    npm uninstall -g paperclipai @paperclipai/cli @anthropic-ai/claude-code claude-code freellmapi 2>/dev/null || true
    npm cache clean --force 2>/dev/null || true
fi
rm -rf /root/.npm /root/.claude /root/.claude.json /root/.paperclip /root/.config/claude /root/.config/paperclip /root/.local/share/claude /root/.local/bin/claude

# 6. Kill any processes owned by 'paperclip' user and remove the user
if id "paperclip" >/dev/null 2>&1; then
    echo "[INFO] Removing 'paperclip' system user..."
    pkill -9 -u paperclip 2>/dev/null || true
    sleep 1
    userdel -r -f paperclip 2>/dev/null || deluser --remove-home paperclip 2>/dev/null || true
fi

sudo systemctl stop postgresql
sudo apt-get purge -y postgresql postgresql-*
sudo apt-get autoremove -y
sudo rm -rf /var/lib/postgresql/
sudo rm -rf /var/log/postgresql/
sudo rm -rf /etc/postgresql/
sudo deluser --remove-home paperclip
sudo deluser --remove-home postgres
sudo delgroup paperclip
sudo delgroup postgres

# 7. Delete specified files and directories
echo "[INFO] Deleting specified directories and files..."
rm -f /root/Ai-dev/setup.py
rm -f /root/Ai-dev/paperclip-server.log
rm -rf /root/AI-DevTeam
rm -rf /home/paperclip
rm -rf /tmp/paperclip* /tmp/claude*

# 8. Verify ports are completely free
echo "[INFO] Verifying ports 3000-3100 and 5100-5500..."
if command -v ss >/dev/null 2>&1; then
    ACTIVE=$(ss -tulpn | awk '{print $5}' | grep -E ':(30[0-9]{2}|3100|51[0-9]{2}|5500)$' || true)
    if [ -z "$ACTIVE" ]; then
        echo "[OK] All ports in 3000-3100 and 5100-5500 are free."
    else
        echo "[WARN] Remaining active listeners:"
        echo "$ACTIVE"
    fi
fi

echo "=== CLEANUP COMPLETE ==="
