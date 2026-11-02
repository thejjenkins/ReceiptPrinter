"""Turns one message into the lines of a Slip (see GLOSSARY.md)."""

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

import emoji

WIDTH = 48  # Font A columns on 80mm paper
MAX_HEADER_WORDS = 3
MAX_HEADER_CHARS = 20

_HEADER = re.compile(r"^([^\n]+?):\s+(.+)$", re.S)


@dataclass(frozen=True)
class Line:
    text: str
    bold: bool = False
    align: Literal["left", "center"] = "left"


def make_slip(text: str, sender: str, sent_at: datetime, held: bool = False) -> list[Line]:
    """The Slip for one message. `sent_at` is shown as-is; pass it in local time."""
    header, body = _split_header(_printable(text))
    when = _when(sent_at) + (" (held)" if held else "")
    rule = Line("-" * WIDTH)
    return [
        Line(_spread(header, when), bold=True),
        rule,
        *(Line(t) for t in _wrap(body)),
        rule,
        Line(f"texted from {sender}", align="center"),
    ]


_SMART_PUNCTUATION = str.maketrans(
    {"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-", "…": "...", " ": " "}
)


def _printable(text: str) -> str:
    """Emoji become [their name]; smart punctuation becomes ASCII. Accents are left
    for the printer's code page."""
    named = emoji.replace_emoji(
        text, replace=lambda _, data: "[" + data["en"].strip(":").replace("_", " ") + "]"
    )
    return named.translate(_SMART_PUNCTUATION)


def _split_header(text: str) -> tuple[str, str]:
    match = _HEADER.match(text)
    if not match:
        return "NOTE", text
    header = match[1].strip()
    if len(header) > MAX_HEADER_CHARS or len(header.split()) > MAX_HEADER_WORDS:
        return "NOTE", text
    return header.upper(), match[2]


def _wrap(body: str) -> list[str]:
    out: list[str] = []
    for paragraph in body.split("\n"):
        line = ""
        for word in paragraph.split():
            while len(word) > WIDTH:
                if line:
                    out.append(line)
                    line = ""
                out.append(word[:WIDTH])
                word = word[WIDTH:]
            if not line:
                line = word
            elif len(line) + 1 + len(word) <= WIDTH:
                line += " " + word
            else:
                out.append(line)
                line = word
        out.append(line)
    return out


def _when(d: datetime) -> str:
    hour = d.hour % 12 or 12
    return f"{d:%a} {d.day} {d:%b} {hour}:{d:%M} {d:%p}"


def _spread(left: str, right: str) -> str:
    return left + " " * max(1, WIDTH - len(left) - len(right)) + right
