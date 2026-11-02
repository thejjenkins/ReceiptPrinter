from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

from receiptprinter.inbox import Inbox
from receiptprinter.printer import PrinterFailed, Problem
from receiptprinter.slip import Line

EASTERN = timezone(timedelta(hours=-5))
JAMES, AMBER, STRANGER = 111, 222, 999
SENDERS = {JAMES: "James", AMBER: "Amber"}
T0 = datetime(2026, 11, 2, 19, 37, tzinfo=timezone.utc)  # 2:37 PM Eastern


class FakePrinter:
    def __init__(self) -> None:
        self.current_problem: Problem | None = None
        self.jams_after: int | None = None  # print this many more slips, then fail
        self.slips: list[list[Line]] = []

    def problem(self) -> Problem | None:
        return self.current_problem

    def print_slip(self, lines: list[Line]) -> None:
        if self.jams_after == 0:
            raise PrinterFailed(Problem.CUTTER_ERROR)
        if self.jams_after is not None:
            self.jams_after -= 1
        self.slips.append(lines)

    def bodies(self) -> list[str]:
        return [slip[2].text for slip in self.slips]

    def headers(self) -> list[str]:
        return [slip[0].text for slip in self.slips]


class FakeReplies:
    def __init__(self) -> None:
        self.sent: list[tuple[int, str]] = []

    def send(self, chat_id: int, text: str) -> None:
        self.sent.append((chat_id, text))


class World:
    def __init__(self, tmp_path: Path) -> None:
        self.printer = FakePrinter()
        self.replies = FakeReplies()
        self.state = tmp_path / "state.json"
        self.update_id = 1000
        self.inbox = self.restart()

    def restart(self) -> Inbox:
        self.inbox = Inbox(self.printer, self.replies, SENDERS, self.state, tz=EASTERN)
        return self.inbox

    def message(self, sender: int, at: datetime = T0, **fields: Any) -> None:
        self.update_id += 1
        update = {
            "update_id": self.update_id,
            "message": {
                "message_id": self.update_id,
                "from": {"id": sender, "first_name": "x"},
                "chat": {"id": sender, "type": "private"},
                "date": int(at.timestamp()),
                **fields,
            },
        }
        self.inbox.handle_update(update, now=at)


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


def test_senders_message_prints_a_slip_in_local_time_without_replying(world: World) -> None:
    world.message(JAMES, text="To-do: buy milk")

    assert world.printer.slips == [
        [
            Line("TO-DO                          Mon 2 Nov 2:37 PM", bold=True),
            Line("-" * 48),
            Line("buy milk"),
            Line("-" * 48),
            Line("texted from James", align="center"),
        ]
    ]
    assert world.replies.sent == []


def test_stranger_is_ignored_silently(world: World) -> None:
    world.message(STRANGER, text="To-do: buy crypto")
    assert world.printer.slips == []
    assert world.replies.sent == []


def test_photo_caption_prints_as_a_normal_slip(world: World) -> None:
    world.message(AMBER, photo=[{"file_id": "abc"}], caption="Prayer: Pray for Austin")
    assert world.printer.bodies() == ["Pray for Austin"]


@pytest.mark.parametrize(
    "fields",
    [
        {"sticker": {"file_id": "s"}},
        {"voice": {"file_id": "v"}},
        {"document": {"file_id": "d"}, "caption": "here's the file"},
        {"photo": [{"file_id": "p"}]},
    ],
    ids=["sticker", "voice", "file-even-with-caption", "photo-without-caption"],
)
def test_non_text_messages_are_ignored_silently(world: World, fields: dict[str, Any]) -> None:
    world.message(JAMES, **fields)
    assert world.printer.slips == []
    assert world.replies.sent == []


WARNING = "⚠️ Printer is out of paper — this will print once it's fixed."


def test_printer_problem_holds_the_message_and_warns_the_sender(world: World) -> None:
    world.printer.current_problem = Problem.OUT_OF_PAPER
    world.message(JAMES, text="To-do: buy milk")

    assert world.printer.slips == []
    assert world.replies.sent == [(JAMES, WARNING)]


def test_each_sender_is_warned_once_per_problem(world: World) -> None:
    world.printer.current_problem = Problem.OUT_OF_PAPER
    world.message(JAMES, text="one")
    world.message(JAMES, text="two")
    world.message(AMBER, text="three")
    world.message(AMBER, text="four")

    assert world.replies.sent == [(JAMES, WARNING), (AMBER, WARNING)]


def test_slip_that_fails_mid_print_is_held_and_warned_about(world: World) -> None:
    world.printer.jams_after = 0
    world.message(AMBER, text="To-do: call plumber")

    assert world.printer.slips == []
    assert world.replies.sent == [
        (AMBER, "⚠️ Printer's paper cutter is jammed — this will print once it's fixed.")
    ]


def test_held_messages_print_in_order_marked_held_at_next_status_check(world: World) -> None:
    world.printer.current_problem = Problem.OUT_OF_PAPER
    world.message(JAMES, text="To-do: first", at=T0)
    world.message(AMBER, text="second", at=T0 + timedelta(minutes=1))

    world.printer.current_problem = None  # paper reloaded
    world.inbox.tick(now=T0 + timedelta(minutes=4))
    assert world.printer.slips == []  # not yet: checks are 5 minutes apart

    world.inbox.tick(now=T0 + timedelta(minutes=5))
    assert world.printer.bodies() == ["first", "second"]
    assert world.printer.headers() == [
        "TO-DO                   Mon 2 Nov 2:37 PM (held)",
        "NOTE                    Mon 2 Nov 2:38 PM (held)",
    ]
    assert len(world.replies.sent) == 2  # only the original warnings


def test_new_message_waits_behind_held_ones_even_if_printer_recovered(world: World) -> None:
    world.printer.current_problem = Problem.OUT_OF_PAPER
    world.message(JAMES, text="first", at=T0)
    world.printer.current_problem = None
    world.message(JAMES, text="second", at=T0 + timedelta(minutes=2))
    assert world.printer.slips == []

    world.inbox.tick(now=T0 + timedelta(minutes=5))
    assert world.printer.bodies() == ["first", "second"]


def test_status_checks_repeat_every_five_minutes_until_fixed(world: World) -> None:
    world.printer.current_problem = Problem.COVER_OPEN
    world.message(JAMES, text="first", at=T0)
    world.inbox.tick(now=T0 + timedelta(minutes=5))
    world.inbox.tick(now=T0 + timedelta(minutes=9))
    assert world.printer.slips == []

    world.printer.current_problem = None
    world.inbox.tick(now=T0 + timedelta(minutes=10))
    assert world.printer.bodies() == ["first"]


def test_print_is_attempted_hourly_even_if_status_still_reports_a_problem(world: World) -> None:
    world.printer.jams_after = 0  # status looks fine, but printing fails
    world.message(JAMES, text="first", at=T0)
    world.printer.jams_after = None
    world.printer.current_problem = Problem.PRINTER_ERROR  # e.g. a confused sensor

    world.inbox.tick(now=T0 + timedelta(minutes=59))
    assert world.printer.slips == []

    world.inbox.tick(now=T0 + timedelta(minutes=60))
    assert world.printer.bodies() == ["first"]


def test_jam_partway_through_held_messages_keeps_the_rest_in_order(world: World) -> None:
    world.printer.current_problem = Problem.OUT_OF_PAPER
    for i, body in enumerate(["one", "two", "three"]):
        world.message(JAMES, text=body, at=T0 + timedelta(seconds=i))

    world.printer.current_problem = None
    world.printer.jams_after = 1
    world.inbox.tick(now=T0 + timedelta(minutes=5))
    assert world.printer.bodies() == ["one"]

    world.printer.jams_after = None
    world.inbox.tick(now=T0 + timedelta(minutes=10))
    assert world.printer.bodies() == ["one", "two", "three"]
    assert len(world.replies.sent) == 1  # still the same Printer Problem


def test_a_later_problem_warns_again(world: World) -> None:
    world.printer.current_problem = Problem.OUT_OF_PAPER
    world.message(JAMES, text="one", at=T0)
    world.printer.current_problem = None
    world.inbox.tick(now=T0 + timedelta(minutes=5))

    world.printer.current_problem = Problem.COVER_OPEN
    world.message(JAMES, text="two", at=T0 + timedelta(hours=2))
    assert world.replies.sent == [
        (JAMES, WARNING),
        (JAMES, "⚠️ Printer's cover is open — this will print once it's fixed."),
    ]


def test_restart_keeps_held_messages_and_who_was_warned(world: World) -> None:
    world.printer.current_problem = Problem.OUT_OF_PAPER
    world.message(JAMES, text="To-do: first", at=T0)
    world.message(AMBER, text="second", at=T0 + timedelta(minutes=1))

    world.restart()  # e.g. power cut, Pi reboots
    world.message(JAMES, text="third", at=T0 + timedelta(minutes=2))
    assert len(world.replies.sent) == 2  # James was already warned before the restart

    world.printer.current_problem = None
    world.inbox.tick(now=T0 + timedelta(minutes=5))
    assert world.printer.bodies() == ["first", "second", "third"]
    assert world.printer.headers()[0] == "TO-DO                   Mon 2 Nov 2:37 PM (held)"


def test_restart_resumes_after_the_last_handled_update(world: World) -> None:
    assert world.inbox.next_offset is None
    world.message(JAMES, text="one")
    world.message(STRANGER, text="spam")
    handled = world.update_id

    assert world.restart().next_offset == handled + 1


def test_edits_are_ignored(world: World) -> None:
    edit = {
        "update_id": 5000,
        "edited_message": {
            "message_id": 1,
            "from": {"id": JAMES},
            "chat": {"id": JAMES},
            "date": int(T0.timestamp()),
            "text": "To-do: buy oat milk",
        },
    }
    world.inbox.handle_update(edit, now=T0)
    assert world.printer.slips == []


def test_warnings_name_the_current_problem_after_it_changes(world: World) -> None:
    world.printer.current_problem = Problem.OUT_OF_PAPER
    world.message(JAMES, text="one", at=T0)

    world.printer.current_problem = Problem.COVER_OPEN  # paper reloaded, cover left open
    world.inbox.tick(now=T0 + timedelta(minutes=5))
    world.message(AMBER, text="two", at=T0 + timedelta(minutes=6))

    assert world.replies.sent[-1] == (
        AMBER,
        "⚠️ Printer's cover is open — this will print once it's fixed.",
    )
