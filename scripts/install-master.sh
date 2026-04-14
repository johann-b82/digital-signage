#!/usr/bin/env bash
# Install the master (CMS + sync server) AND the local player on a Raspberry Pi.
# Tested on Raspberry Pi OS Lite 64-bit.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
INSTALL_DIR="/opt/signage"
DATA_DIR="/var/lib/signage"
USER_NAME="signage"

sudo apt-get update
sudo apt-get install -y python3-venv python3-pip mpv nodejs npm

id -u "$USER_NAME" >/dev/null 2>&1 || sudo useradd -r -m -s /usr/sbin/nologin "$USER_NAME"

sudo mkdir -p "$INSTALL_DIR" "$DATA_DIR"
sudo cp -r "$REPO_DIR/master" "$INSTALL_DIR/"
sudo cp -r "$REPO_DIR/slave" "$INSTALL_DIR/"
sudo cp -r "$REPO_DIR/web" "$INSTALL_DIR/"

# Master venv
sudo python3 -m venv "$INSTALL_DIR/master/.venv"
sudo "$INSTALL_DIR/master/.venv/bin/pip" install --upgrade pip
sudo "$INSTALL_DIR/master/.venv/bin/pip" install "$INSTALL_DIR/master"

# Slave venv (for local player on master box)
sudo python3 -m venv "$INSTALL_DIR/slave/.venv"
sudo "$INSTALL_DIR/slave/.venv/bin/pip" install --upgrade pip
sudo "$INSTALL_DIR/slave/.venv/bin/pip" install "$INSTALL_DIR/slave"

# Build web UI
(cd "$INSTALL_DIR/web" && sudo npm install && sudo npm run build)

sudo chown -R "$USER_NAME:$USER_NAME" "$INSTALL_DIR" "$DATA_DIR"

sudo cp "$REPO_DIR/scripts/signage-master.service" /etc/systemd/system/
sudo cp "$REPO_DIR/scripts/signage-player.service" /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now signage-master.service

echo ""
echo "Master is running at http://$(hostname -I | awk '{print $1}'):8000"
echo "To also run the local player on this Pi:"
echo "  1. Create a 'Master screen' device in the web UI and copy its pairing code"
echo "  2. sudo tee /etc/signage/slave.env <<EOF"
echo "     SIGNAGE_MASTER_URL=http://localhost:8000"
echo "     SIGNAGE_PAIRING_CODE=XXXXXX"
echo "     EOF"
echo "  3. sudo systemctl enable --now signage-player.service"
