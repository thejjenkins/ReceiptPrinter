# ReceiptPrinter

Text a Telegram bot from your phone; a **Slip** prints on the network receipt printer at home.

```
To-do: buy milk          →   TO-DO                          Mon 2 Nov 2:37 PM
                             ------------------------------------------------
                             buy milk
                             ------------------------------------------------
                                            texted from James
```

- Text before the first `": "` becomes the **Header** (at most 3 words, 20 characters); otherwise `NOTE`.
- Only known **Senders** print. Others are ignored, and their Telegram ID is logged.
- Emoji print as names: 📦 → `[package]`. Only text messages print; photos, stickers and the rest are ignored.
- If printing fails (a **Print Failure**), the bot replies ⚠️ and the message is not retried. Resend it once the printer is fixed.

Vocabulary: [GLOSSARY.md](GLOSSARY.md). Why there's no cloud server: [ADR 0001](docs/adr/0001-telegram-bot-polled-from-pi.md).

## Setup on the Pi

1. Make a bot with **@BotFather** (`/newbot`) and copy the token.
2. `git clone <repo> && cd ReceiptPrinter && ./deploy/install.sh`
3. Fill in `~/.config/receiptprinter/receiptprinter.env`:
   ```
   BOT_TOKEN=...
   PRINTER_IP=192.168.1.87
   SENDERS=583920471:James,771230984:Amber
   ```
   To find an ID, message the bot and look for `Ignored <id>` in `journalctl -u receiptprinter`.
4. `sudo systemctl start receiptprinter`

Update: `git pull && sudo systemctl restart receiptprinter`. Logs: `journalctl -u receiptprinter -f`.

## Development

```bash
python -m venv .venv && .venv/bin/pip install -e ".[dev]" && .venv/bin/pytest
```
