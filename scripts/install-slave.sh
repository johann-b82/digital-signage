#!/usr/bin/env bash
# Install the slave (player + sync agent) on a Raspberry Pi.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
INSTALL_DIR="/opt/signage"
USER_NAME="signage"

if [ $# -lt 2 ]; then
  echo "Usage: $0 <master-url> <pairing-code>"
  echo "Example: $0 http://192.168.1.10:8000 ABCD23"
  exit 1
fi
MASTER_URL="$1"
PAIRING="$2"

sudo apt-get update
sudo apt-get install -y python3-venv python3-pip mpv

id -u "$USER_NAME" >/dev/null 2>&1 || sudo useradd -r -m -s /usr/sbin/nologin "$USER_NAME"
sudo mkdir -p "$INSTALL_DIR" /var/lib/signage-player /etc/signage
sudo cp -r "$REPO_DIR/slave" "$INSTALL_DIR/"

sudo python3 -m venv "$INSTALL_DIR/slave/.venv"
sudo "$INSTALL_DIR/slave/.venv/bin/pip" install --upgrade pip
sudo "$INSTALL_DIR/slave/.venv/bin/pip" install "$INSTALL_DIR/slave"

sudo tee /etc/signage/slave.env >/dev/null <<EOF
SIGNAGE_MASTER_URL=$MASTER_URL
SIGNAGE_PAIRING_CODE=$PAIRING
EOF

sudo chown -R "$USER_NAME:$USER_NAME" "$INSTALL_DIR" /var/lib/signage-player /etc/signage

sudo cp "$REPO_DIR/scripts/signage-player.service" /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now signage-player.service

echo "Slave installed and started. Check status with: sudo systemctl status signage-player"
