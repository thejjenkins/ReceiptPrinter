# Telegram bot polled directly from the Pi, no cloud tier

Senders message a Telegram bot, and the Raspberry Pi Zero 2 W driving the printer long-polls the Telegram Bot API itself; there is no SMS number, webhook endpoint, cloud database, or anything exposed to the internet. We chose this over Twilio SMS + a cloud inbox because it is free, has one moving part instead of three, makes "printed" replies trivial, and identifies Senders by Telegram user ID — at the cost of using the Telegram app instead of Messages.

## Consequences

- Telegram holds undelivered updates for at most 24 hours, so if the Pi is offline longer than that, messages are lost. Accepted because the Pi is already always on as the household Pi-hole. If this bites, add a cloud inbox in front (webhook → store → Pi polls) without changing the Slip side.
- The original repo's Turso/libSQL database, OpenAI parsing, and Arcade/Gmail integrations have no role in this design.
