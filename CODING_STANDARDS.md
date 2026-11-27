# Coding Standards

Read during review. Tests and `bash -n` run in CI; these are the judgement calls.

- **Keep it one small file.** `receiptprinter.py` should stay short and plain. Add a module or abstraction only when the user asks for it.
- **One test seam:** `slip()` (Header rules, wrapping, emoji names, punctuation). Printing and Telegram are left untested and checked on the real printer.
- **Never log the Telegram URL.** It holds the bot token.
- **Vocabulary:** names use the terms in [GLOSSARY.md](GLOSSARY.md), and none of its _Avoid_ words.
