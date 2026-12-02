#!/usr/bin/env bash
# Install ReceiptPrinter on the Pi. Run from the repo folder as your normal user.
set -euo pipefail
REPO=$(cd "$(dirname "$0")/.." && pwd)
CONF="$HOME/.config/receiptprinter"

sudo apt-get install -y python3-venv
python3 -m venv "$REPO/.venv"
"$REPO/.venv/bin/pip" install --quiet "$REPO"

mkdir -p "$CONF" && chmod 700 "$CONF"
if [[ ! -f "$CONF/receiptprinter.env" ]]; then
  cat >"$CONF/receiptprinter.env" <<END
BOT_TOKEN=paste-token-from-BotFather-here
PRINTER_IP=192.168.1.87
SENDERS=1234567890:James
BIBLE_TOKEN=paste-bible-token-from-YouVersion-here
END
fi
chmod 600 "$CONF/receiptprinter.env"

sed -e "s|@USER@|$USER|g" -e "s|@REPO@|$REPO|g" -e "s|@HOME@|$HOME|g" \
  "$REPO/deploy/receiptprinter.service" | sudo tee /etc/systemd/system/receiptprinter.service >/dev/null
sed -e "s|@USER@|$USER|g" -e "s|@REPO@|$REPO|g" -e "s|@HOME@|$HOME|g" \n  "$REPO/deploy/votd.service" | sudo tee /etc/systemd/system/votd.service >/dev/null
sudo cp "$REPO/deploy/votd.timer" /etc/systemd/system/votd.timer
sudo systemctl daemon-reload
sudo systemctl enable receiptprinter votd.timer
echo "Edit $CONF/receiptprinter.env, then: sudo systemctl start receiptprinter votd.timer"
