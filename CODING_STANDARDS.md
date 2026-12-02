# Coding Standards

Read during review.

- **Keep it one small file.** `receiptprinter.py` should stay short and plain. Add a module or abstraction only when the user asks for it.
- **No automated tests.** Changes are checked on the real printer.
- **Never log the Telegram URL.** It holds the bot token.
- **Vocabulary:** names use the terms in [GLOSSARY.md](GLOSSARY.md), and none of its _Avoid_ words.
