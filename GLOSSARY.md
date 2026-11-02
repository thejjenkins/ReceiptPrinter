# Receipt Printer Inbox

A household messages thoughts to a Telegram bot while out; each one comes out of the receipt printer at home, waiting for them.

## Language

**Slip**:
One printed piece of receipt paper for one message: a header line with the Header and when the Sender sent it (marked "held" if it was a Held Message), the Body, and a footer naming the Sender, ending in a cut.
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

**Printer Problem**:
A condition that stops the printer from producing Slips: out of paper, cover open, offline, a cutter error, or another error the printer reports. The only time the bot ever replies to a Sender, once per Problem.
_Avoid_: Error, failure, outage

**Held Message**:
A message that arrived during a Printer Problem and will become a Slip, in arrival order, once the Problem clears.
_Avoid_: Queued task, pending job, retry
