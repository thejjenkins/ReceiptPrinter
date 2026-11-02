#!/usr/bin/env bash
# Install ReceiptPrinter on the Raspberry Pi. Run from the repo folder as your normal
# user (not root):   ./deploy/install.sh 0fe6 811e
# The two arguments are the printer's USB vendor and product IDs from `lsusb`.
set -euo pipefail

if [[ $# -ne 2 ]]; then
  echo "usage: $0 <vendor-id> <product-id>   (from lsusb, e.g. 0fe6 811e)" >&2
  exit 1
fi
VENDOR=$1
PRODUCT=$2
REPO=$(cd "$(dirname "$0")/.." && pwd)
CONF="$HOME/.config/receiptprinter"

echo "==> System packages"
sudo apt-get install -y python3-venv libusb-1.0-0

echo "==> Python environment"
python3 -m venv "$REPO/.venv"
"$REPO/.venv/bin/pip" install --quiet --upgrade pip
"$REPO/.venv/bin/pip" install --quiet "$REPO"

echo "==> Let $USER use the printer without root"
sudo tee /etc/udev/rules.d/99-receiptprinter.rules >/dev/null <<EOF
SUBSYSTEM=="usb", ATTRS{idVendor}=="$VENDOR", ATTRS{idProduct}=="$PRODUCT", MODE="0660", GROUP="lp"
EOF
sudo usermod -aG lp "$USER"
sudo udevadm control --reload-rules && sudo udevadm trigger

echo "==> Config in $CONF"
mkdir -p "$CONF"
chmod 700 "$CONF"
if [[ ! -f "$CONF/receiptprinter.env" ]]; then
  cat >"$CONF/receiptprinter.env" <<EOF
RECEIPTPRINTER_BOT_TOKEN=paste-token-from-BotFather-here
RECEIPTPRINTER_USB=$VENDOR:$PRODUCT
EOF
fi
chmod 600 "$CONF/receiptprinter.env"
if [[ ! -f "$CONF/senders.toml" ]]; then
  cat >"$CONF/senders.toml" <<'EOF'
# Telegram user ID = first name printed on the Slip.
# Find IDs with: set -a; . ~/.config/receiptprinter/receiptprinter.env; .venv/bin/python -m receiptprinter whoami
# 583920471 = "James"
EOF
fi

echo "==> systemd service"
sed -e "s|@USER@|$USER|g" -e "s|@REPO@|$REPO|g" -e "s|@HOME@|$HOME|g" \
  "$REPO/deploy/receiptprinter.service" | sudo tee /etc/systemd/system/receiptprinter.service >/dev/null
sudo systemctl daemon-reload
sudo systemctl enable receiptprinter

cat <<EOF

Installed. Next:
  1. Put the bot token in $CONF/receiptprinter.env
  2. Log out and back in (for the lp group), then find your Telegram IDs:
       set -a; . $CONF/receiptprinter.env; set +a
       .venv/bin/python -m receiptprinter whoami
  3. Add them to $CONF/senders.toml
  4. .venv/bin/python -m receiptprinter test-print
  5. sudo systemctl start receiptprinter && journalctl -u receiptprinter -f
EOF
