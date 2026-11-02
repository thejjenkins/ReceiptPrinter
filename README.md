# ReceiptPrinter

Message a Telegram bot from your phone; a **Slip** prints on the receipt printer at home, waiting for you.

```
To-do: buy milk          →   TO-DO                          Mon 2 Nov 2:37 PM
                             ------------------------------------------------
                             buy milk
                             ------------------------------------------------
                                            texted from James
```

- Text before the first `": "` becomes the **Header** (at most 3 words, 20 characters, printed in capitals); otherwise it's `NOTE`.
- Only known **Senders** print; anyone else is ignored silently.
- Emoji print as their names: 📦 → `[package]`.
- Photo captions print; stickers, voice notes, files and edits are ignored.
- If the printer is out of paper (or the cover is open, or it's unplugged…), messages are **held** on the Pi, each Sender gets one ⚠️ reply, and the held Slips print in order, marked `(held)`, once it's fixed. That's the only time the bot ever replies.

Vocabulary: [GLOSSARY.md](GLOSSARY.md). Why there is no cloud server: [ADR 0001](docs/adr/0001-telegram-bot-polled-from-pi.md).

## Hardware

- Raspberry Pi Zero 2 W (happily shares with Pi-hole), powered through **PWR IN** with a 5 V / 2.5 A supply
- 80 mm USB ESC/POS printer with auto-cutter, on its own power brick, plugged into the Pi's **USB** port through a micro-USB **OTG** adapter

## Setup on the Pi

1. Create a bot: message **@BotFather** in Telegram → `/newbot` → copy the token.
2. Plug in the printer and find its IDs: `lsusb` → e.g. `ID 0fe6:811e`.
3. Install:
   ```bash
   git clone https://github.com/<you>/ReceiptPrinter && cd ReceiptPrinter
   ./deploy/install.sh 0fe6 811e
   ```
4. Follow the steps it prints: paste the token, run `whoami` and message the bot from each phone, add the IDs to `~/.config/receiptprinter/senders.toml`:
   ```toml
   583920471 = "James"
   771230984 = "Amber"
   ```
5. `test-print`, then `sudo systemctl start receiptprinter`.

Update later with `git pull && .venv/bin/pip install . && sudo systemctl restart receiptprinter`.
Logs: `journalctl -u receiptprinter -f`.

### Commands

| | |
|---|---|
| `python -m receiptprinter run` | the service (systemd runs this) |
| `python -m receiptprinter whoami` | show the Telegram ID of whoever messages the bot (stop the service first) |
| `python -m receiptprinter status` | ask the printer whether it has a problem |
| `python -m receiptprinter test-print` | print one sample Slip |

### First-day hardware checks

Not yet verified on real hardware — please confirm once:

- [ ] `test-print` prints and cuts; `café` prints with its accent.
- [ ] Open the cover / pull the paper → `status` names the right problem.
- [ ] With paper pulled, message the bot → one ⚠️ reply; reload paper → the Slip prints within 5 minutes, marked `(held)`.

If `status` always says *offline* but printing works, your printer may use different USB endpoints; see `EscposUsbPrinter` in `receiptprinter/printer.py`.

## Development

```bash
python -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/pytest
.venv/bin/mypy
```
