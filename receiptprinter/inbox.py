"""Decides what happens to each incoming Telegram update: print it, hold it, or ignore it.

Everything that must survive a restart (Held Messages, who has been warned about the
current Printer Problem, and how far through Telegram's updates we are) is saved to a
small JSON state file after every change.
"""

import json
import logging
import os
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone, tzinfo
from pathlib import Path
from typing import Any, Protocol

from receiptprinter.printer import Printer, PrinterFailed, Problem
from receiptprinter.slip import Line, make_slip

log = logging.getLogger(__name__)

STATUS_CHECK_EVERY = timedelta(minutes=5)
ATTEMPT_ANYWAY_EVERY = timedelta(hours=1)
_NEVER = datetime.min.replace(tzinfo=timezone.utc)


class Replies(Protocol):
    def send(self, chat_id: int, text: str) -> None: ...


@dataclass
class Message:
    """An incoming message from a Sender, reduced to what a Slip needs."""

    text: str
    sender: str
    sent_at: datetime


class Inbox:
    def __init__(
        self,
        printer: Printer,
        replies: Replies,
        senders: dict[int, str],
        state_path: Path,
        tz: tzinfo | None = None,
    ) -> None:
        self._printer = printer
        self._replies = replies
        self._senders = senders
        self._state_path = state_path
        self._tz = tz
        self._held: list[Message] = []  # the Held Messages, in arrival order
        self._problem: Problem | None = None
        self._warned: set[int] = set()  # Sender IDs warned about the current Problem
        self._last_status_check = self._last_attempt = _NEVER
        self.next_offset: int | None = None
        self._load()

    def handle_update(self, update: dict[str, Any], now: datetime) -> None:
        """Handle one Telegram update. Only returns once the message is printed, held,
        or deliberately ignored, so it is then safe to confirm it to Telegram."""
        self._handle(update, now)
        self.next_offset = int(update["update_id"]) + 1
        self._save()

    def tick(self, now: datetime) -> None:
        """Call regularly. While a Printer Problem lasts, checks the printer every
        five minutes and prints the Held Messages once it is fixed; once an hour it
        tries printing anyway, in case the status itself is wrong."""
        if self._problem is None:
            return
        if now - self._last_attempt >= ATTEMPT_ANYWAY_EVERY:
            self._print_held(now)
        elif now - self._last_status_check >= STATUS_CHECK_EVERY:
            self._last_status_check = now
            problem = self._printer.problem()
            if problem is None:
                self._print_held(now)
            else:
                self._problem = problem  # it may have changed, e.g. paper in, cover open
        self._save()

    def _handle(self, update: dict[str, Any], now: datetime) -> None:
        message = update.get("message")
        if message is None:  # edits and anything else Telegram sends
            return
        sender_id = message.get("from", {}).get("id")
        sender = self._senders.get(sender_id)
        if sender is None:
            log.info("Ignoring message from unknown Telegram user %s", sender_id)
            return
        text = _printable_text(message)
        if text is None:
            return
        incoming = Message(
            text, sender, datetime.fromtimestamp(message["date"], tz=timezone.utc)
        )

        if self._problem is None:
            problem = self._printer.problem()
            if problem is None:
                try:
                    self._printer.print_slip(self._slip(incoming, held=False))
                    return
                except PrinterFailed as failed:
                    problem = failed.problem
            log.warning("Printer Problem: %s", problem.value)
            self._problem = problem
            self._last_status_check = self._last_attempt = now
        self._held.append(incoming)
        self._warn(sender_id, int(message["chat"]["id"]), self._problem)

    def _print_held(self, now: datetime) -> None:
        self._last_attempt = now
        while self._held:
            try:
                self._printer.print_slip(self._slip(self._held[0], held=True))
            except PrinterFailed as failed:
                self._problem = failed.problem
                return
            self._held.pop(0)
            self._save()
        log.info("Printer Problem cleared")
        self._problem = None
        self._warned.clear()

    def _slip(self, message: Message, held: bool) -> list[Line]:
        local = message.sent_at.astimezone(self._tz)
        return make_slip(message.text, message.sender, local, held=held)

    def _warn(self, sender_id: int, chat_id: int, problem: Problem) -> None:
        """Each Sender hears about a Printer Problem once."""
        if sender_id in self._warned:
            return
        self._warned.add(sender_id)
        try:
            self._replies.send(chat_id, f"⚠️ {problem.value} — this will print once it's fixed.")
        except Exception:
            log.exception("Could not send Printer Problem warning to %s", chat_id)

    def _save(self) -> None:
        state = {
            "next_offset": self.next_offset,
            "problem": self._problem.name if self._problem else None,
            "warned": sorted(self._warned),
            "last_status_check": self._last_status_check.isoformat(),
            "last_attempt": self._last_attempt.isoformat(),
            "held": [
                {"text": m.text, "sender": m.sender, "sent_at": m.sent_at.isoformat()}
                for m in self._held
            ],
        }
        tmp = self._state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self._state_path)  # atomic: a power cut never leaves half a file

    def _load(self) -> None:
        if not self._state_path.exists():
            return
        state = json.loads(self._state_path.read_text(encoding="utf-8"))
        self.next_offset = state["next_offset"]
        self._problem = Problem[state["problem"]] if state["problem"] else None
        self._warned = set(state["warned"])
        self._last_status_check = datetime.fromisoformat(state["last_status_check"])
        self._last_attempt = datetime.fromisoformat(state["last_attempt"])
        self._held = [
            Message(m["text"], m["sender"], datetime.fromisoformat(m["sent_at"]))
            for m in state["held"]
        ]


def _printable_text(message: dict[str, Any]) -> str | None:
    """The text a message would print: its text, or a photo's caption. None otherwise."""
    if "text" in message:
        return str(message["text"])
    if "photo" in message and "caption" in message:
        return str(message["caption"])
    return None
