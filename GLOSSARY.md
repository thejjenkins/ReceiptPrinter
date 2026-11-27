# Receipt Printer Inbox

A household messages thoughts to a Telegram bot while out; each one comes out of the receipt printer at home, waiting for them.

## Language

**Slip**:
One printed piece of receipt paper for one message: a header line with the Header and when the Sender sent it, the Body, and a footer naming the Sender, ending in a cut.
_Avoid_: Task card, card, receipt, ticket

**Header**:
The short label (at most three words) a Sender puts before the first ": " in a message (e.g. "To-do", "Prayer"), printed at the top of the Slip. "NOTE" when the Sender gives none.
_Avoid_: Category, tag, title, type

**Body**:
The rest of the message after the Header — the thought itself.
_Avoid_: Message, content, task

**Sender**:
A household member whose Telegram account the bot knows, shown on the Slip by first name (e.g. James, Amber). Messages from anyone else never become Slips.
_Avoid_: User, contact, chat

**Print Failure**:
A message that did not become a Slip because the printer could not be reached or refused it. The Sender is told right away and the message is not retried; they resend it once the printer is fixed. The only time the bot ever replies to a Sender.
_Avoid_: Printer Problem, Held Message, error, outage
