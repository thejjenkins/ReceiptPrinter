"""Command line:

    python -m receiptprinter run          # the service: poll Telegram, print Slips
    python -m receiptprinter whoami       # print the Telegram user ID of whoever messages the bot
    python -m receiptprinter status       # ask the printer whether it has a Printer Problem
    python -m receiptprinter test-print   # print one sample Slip
"""

import argparse
import logging
import sys
import time
from datetime import datetime, timezone

from receiptprinter import config
from receiptprinter.inbox import Inbox
from receiptprinter.printer import EscposUsbPrinter, PrinterFailed
from receiptprinter.slip import make_slip
from receiptprinter.telegram import TelegramBot, TelegramError

POLL_SECONDS = 30  # also how often tick() runs at most
RETRY_AFTER_NETWORK_ERROR = 15

log = logging.getLogger("receiptprinter")


def _printer() -> EscposUsbPrinter:
    return EscposUsbPrinter(*config.printer_usb_ids())


def run() -> None:
    bot = TelegramBot(config.bot_token())
    state = config.home() / "state.json"
    state.parent.mkdir(parents=True, exist_ok=True)
    inbox = Inbox(_printer(), bot, config.senders(), state)
    log.info("Listening for messages")
    while True:
        try:
            updates = bot.get_updates(inbox.next_offset, timeout=POLL_SECONDS)
        except TelegramError as e:
            log.warning("%s; retrying in %ss", e, RETRY_AFTER_NETWORK_ERROR)
            time.sleep(RETRY_AFTER_NETWORK_ERROR)
            updates = []
        for update in updates:
            inbox.handle_update(update, now=datetime.now(timezone.utc))
        inbox.tick(now=datetime.now(timezone.utc))


def whoami() -> None:
    bot = TelegramBot(config.bot_token())
    print("Message the bot from each phone. Ctrl+C when done.")
    print("(Stop the service first: sudo systemctl stop receiptprinter)\n")
    offset = None
    while True:
        for update in bot.get_updates(offset, timeout=POLL_SECONDS):
            offset = update["update_id"] + 1
            sender = update.get("message", {}).get("from", {})
            name = " ".join(filter(None, [sender.get("first_name"), sender.get("last_name")]))
            print(f'{sender.get("id")} = "{sender.get("first_name", "")}"    # {name}')


def status() -> None:
    problem = _printer().problem()
    print(problem.value if problem else "Printer is ready")


def test_print() -> None:
    lines = make_slip(
        "Test: If you can read this, the printer works. café “quotes” 📦",
        sender="ReceiptPrinter",
        sent_at=datetime.now(),
    )
    try:
        _printer().print_slip(lines)
    except PrinterFailed as e:
        sys.exit(f"Did not print: {e.problem.value}")
    print("Sent. Check the paper.")


def main() -> None:
    parser = argparse.ArgumentParser(prog="receiptprinter")
    parser.add_argument("command", choices=["run", "whoami", "status", "test-print"])
    command = parser.parse_args().command
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    try:
        {"run": run, "whoami": whoami, "status": status, "test-print": test_print}[command]()
    except config.ConfigError as e:
        sys.exit(str(e))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
