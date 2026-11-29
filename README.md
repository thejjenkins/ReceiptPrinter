# ReceiptPrinter

Text a Telegram bot from your phone; a **Slip** prints on the network receipt printer at home.

```
<To-do> buy milk         →                       To-do
                             ------------------------------------------------
                             buy milk
                             ------------------------------------------------
                                                 James
                                           Mon 2 Nov 2:37 PM
```

- Text in angle brackets at the start of the message (`<To-do>`) becomes the **Header**, printed large, centered and in the case you typed. There's no length limit: long Headers wrap across lines. With no brackets, or empty ones (`<>`), the Header is `NOTE`.
- Only known **Senders** print. Others are ignored, and their Telegram ID is logged.
- Emoji print as names: 📦 → `[package]`. Only text messages print; photos, stickers and the rest are ignored.
- If printing fails (a **Print Failure**), the bot replies ⚠️ and the message is not retried. Resend it once the printer is fixed.

Vocabulary: [GLOSSARY.md](GLOSSARY.md). Why there's no cloud server: [ADR 0001](docs/adr/0001-telegram-bot-polled-from-pi.md).

## Setup on the Pi

1. Make a bot with **@BotFather** (`/newbot`) and copy the token.
2. `git clone <repo> && cd ReceiptPrinter && chmod +x ./deploy/install.sh && sudo ./deploy/install.sh`
3. Fill in `~/.config/receiptprinter/receiptprinter.env`:
   ```
   BOT_TOKEN=...
   PRINTER_IP=192.168.1.87
   SENDERS=1234567890:Person1,9876543210:Person2
   ```
   To find an ID, message the bot and look for `Ignored <id>` in `journalctl -u receiptprinter`.
4. `sudo systemctl start receiptprinter`

Update: `git pull && sudo systemctl restart receiptprinter`. Logs: `journalctl -u receiptprinter -f`.

## Development

```bash
python -m venv .venv && .venv/bin/pip install -e ".[dev]" && .venv/bin/pytest
```
