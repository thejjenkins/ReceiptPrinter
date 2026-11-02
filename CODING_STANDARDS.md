# Coding Standards

Read during review. Mechanical checks (tests, mypy strict, `bash -n`) run in CI; these are the judgement calls.

## Test seams

Tests go through exactly three public seams:

- `make_slip` (`receiptprinter/slip.py`): Header rules, wrapping, emoji names, the `(held)` marker.
- `Inbox.handle_update` / `Inbox.tick` (`receiptprinter/inbox.py`): print, hold, ignore, warn, retry, restart. Use the `FakePrinter` / `FakeReplies` in `tests/test_inbox.py`; feed Telegram-shaped update dicts.
- `decode_status` (`receiptprinter/printer.py`): DLE EOT status bytes to a Printer Problem. Expected values come from Epson's ESC/POS reference, never from the code's own masks.

A new behaviour gets its test at one of these seams. A new seam is agreed with the user first.

## Adapters

`EscposUsbPrinter`, `TelegramBot`, `config`, and `__main__` are thin adapters, left untested on purpose and verified on real hardware. Keep logic out of them: anything worth a test moves behind a seam above. An adapter not yet verified against the real printer or API says so in its docstring.

## Vocabulary

Names in code and tests use the terms in [GLOSSARY.md](GLOSSARY.md) with the meanings defined there, and none of its _Avoid_ words. A type or variable named for a glossary term holds exactly that concept (e.g. `_held` holds Held Messages only). See [docs/agents/domain.md](docs/agents/domain.md).
