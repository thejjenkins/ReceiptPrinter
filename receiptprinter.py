"""Text a Telegram bot; a Slip prints on the network receipt printer.

Env: BOT_TOKEN, PRINTER_IP, SENDERS=1234567890:James
"""

import logging
import os
import re
import textwrap
import time
from datetime import datetime
from typing import Any

import emoji
import requests
from escpos.printer import Network

WIDTH = 48  # Font A columns on 80mm paper
HEADER = re.compile(r"^\s*<([^>]*)>\s*(.*)$", re.S) # Anything in angle brackets at the start of the message is treated as a header, e.g. "<Header> Body"
ASCII = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-", "…": "...", " ": " "})

log = logging.getLogger("receiptprinter")

def slip(text: str, sender: str, sent_at: datetime) -> list[str]:
    """The lines of one Slip: Header + time, rule, Body, rule, Sender."""
    text = emoji.replace_emoji(text, lambda _, d: "[" + d["en"].strip(":").replace("_", " ") + "]")
    text = text.translate(ASCII)
    header, body = "NOTE", text
    m = HEADER.match(text)
    if m:
        header, body = m[1].strip() or "NOTE", m[2]
    header = "\n".join(textwrap.wrap(header, WIDTH // 2))  # double width: 24 cols per line
    when = f"{sent_at:%a} {sent_at.day} {sent_at:%b} {sent_at.hour % 12 or 12}:{sent_at:%M} {sent_at:%p}"
    wrapped = [
        line
        for para in body.split("\n")
        for line in textwrap.wrap(para, WIDTH, break_on_hyphens=False) or [""]
    ]
    rule = "-" * WIDTH
    return [header, rule, *wrapped, rule, f"{sender}", when]

def print_slip(ip: str, lines: list[str]) -> None:
    p = Network(ip)
    try:
        p.set(align = "center", bold=True, double_width=True, double_height=True)
        p.textln(lines[0])
        p.set(align = "left", bold=False, normal_textsize = True)
        for line in lines[1:-2]:
            p.textln(line)
        p.set(align="center")
        p.textln(lines[-2])
        p.textln(lines[-1])
        p.cut()
    finally:
        p.close()

def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    api = f"https://api.telegram.org/bot{os.environ['BOT_TOKEN']}/"
    ip = os.environ["PRINTER_IP"]
    senders = {int(i): n for i, n in (s.split(":") for s in os.environ["SENDERS"].split(","))}

    def call(method: str, **params: Any) -> Any:
        body = requests.post(api + method, json=params, timeout=40).json()
        if not body.get("ok"):
            raise RuntimeError(f"{method}: {body.get('description')}")
        return body["result"]

    offset = None
    log.info("Listening for messages")
    while True:
        try:
            updates = call("getUpdates", offset=offset, timeout=30, allowed_updates=["message"])
        except Exception as e:  # never log the request URL: it holds the token
            log.warning("Telegram: %s", e if isinstance(e, RuntimeError) else type(e).__name__)
            time.sleep(15)
            continue
        for update in updates:
            offset = update["update_id"] + 1
            msg = update.get("message", {})
            user = msg.get("from", {})
            if "text" not in msg:
                continue
            if user.get("id") not in senders:
                log.info("Ignored %s (%s)", user.get("id"), user.get("first_name"))
                continue
            try:
                print_slip(ip, slip(msg["text"], senders[user["id"]], datetime.fromtimestamp(msg["date"])))
            except Exception as e:
                log.warning("Print Failure: %r", e)
                try:
                    call("sendMessage", chat_id=msg["chat"]["id"],
                         text=f"⚠️ Didn't print ({type(e).__name__}). Resend when it's fixed.")
                except Exception as e:
                    log.warning("Could not reply: %s", type(e).__name__)


if __name__ == "__main__":
    main()
