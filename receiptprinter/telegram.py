"""Minimal Telegram Bot API client (long polling), using only the standard library.

Untested adapter: exercised for real by `python -m receiptprinter whoami`.
"""

import json
import urllib.error
import urllib.request
from typing import Any


class TelegramError(Exception):
    pass


class TelegramBot:
    def __init__(self, token: str) -> None:
        self._base = f"https://api.telegram.org/bot{token}/"

    def get_updates(self, offset: int | None, timeout: int) -> list[dict[str, Any]]:
        """Wait up to `timeout` seconds for new messages. Passing `offset` confirms
        every update before it, so Telegram won't send those again."""
        params: dict[str, Any] = {"timeout": timeout, "allowed_updates": ["message"]}
        if offset is not None:
            params["offset"] = offset
        result: list[dict[str, Any]] = self._call("getUpdates", params, timeout + 10)
        return result

    def send(self, chat_id: int, text: str) -> None:
        self._call("sendMessage", {"chat_id": chat_id, "text": text}, 15)

    def _call(self, method: str, params: dict[str, Any], timeout: float) -> Any:
        request = urllib.request.Request(
            self._base + method,
            data=json.dumps(params).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                body = json.load(response)
        except urllib.error.HTTPError as e:  # Telegram explains errors in the body
            body = json.loads(e.read() or b"{}")
            # Never include the URL: it contains the bot token.
            raise TelegramError(f"{method}: HTTP {e.code} {body.get('description', '')}") from None
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise TelegramError(f"{method}: {type(e).__name__}") from None
        if not body.get("ok"):
            raise TelegramError(f"{method}: {body.get('description', 'unknown error')}")
        return body["result"]
