from datetime import datetime

from receiptprinter.slip import Line, make_slip

SENT = datetime(2026, 11, 2, 14, 37)
RULE = Line("-" * 48)


def texts(lines: list[Line]) -> list[str]:
    return [line.text for line in lines]


def test_header_before_colon_space_becomes_uppercase_header() -> None:
    assert make_slip("To-do: buy milk", sender="James", sent_at=SENT) == [
        Line("TO-DO                          Mon 2 Nov 2:37 PM", bold=True),
        RULE,
        Line("buy milk"),
        RULE,
        Line("texted from James", align="center"),
    ]


def test_message_without_header_gets_NOTE_and_keeps_all_text() -> None:
    lines = make_slip("call dentist at 3:30", sender="Amber", sent_at=SENT)
    assert texts(lines)[0].startswith("NOTE ")
    assert texts(lines)[2] == "call dentist at 3:30"


def test_long_text_before_colon_is_not_a_header() -> None:
    text = "Ask Professor Okafor whether chapter 3: methods needs data"
    lines = make_slip(text, sender="James", sent_at=SENT)
    assert texts(lines)[0].startswith("NOTE ")
    assert " ".join(texts(lines)[2:-2]) == text


def test_body_wraps_at_word_boundaries_within_48_columns() -> None:
    text = (
        "Email Professor Okafor about moving my thesis committee meeting "
        "to the week after Thanksgiving"
    )
    lines = make_slip(text, sender="James", sent_at=SENT)
    assert texts(lines)[2:-2] == [
        "Email Professor Okafor about moving my thesis",
        "committee meeting to the week after Thanksgiving",  # exactly 48: fits
    ]


def test_typed_line_breaks_and_blank_lines_are_kept() -> None:
    lines = make_slip("Groceries: eggs\nbread\n\noat milk", sender="Amber", sent_at=SENT)
    assert texts(lines)[2:-2] == ["eggs", "bread", "", "oat milk"]


def test_word_longer_than_a_line_is_hard_broken() -> None:
    url = "https://example.com/" + "a" * 60
    lines = make_slip(f"Read: {url}", sender="James", sent_at=SENT)
    assert texts(lines)[2:-2] == [url[:48], url[48:]]


def test_held_slip_marks_its_sent_time_as_held() -> None:
    lines = make_slip("To-do: buy milk", sender="James", sent_at=SENT, held=True)
    assert lines[0] == Line("TO-DO                   Mon 2 Nov 2:37 PM (held)", bold=True)


def test_longest_header_with_longest_held_time_fits_one_line() -> None:
    header = "Weekend house chores"  # 20 chars, 3 words: the limit
    sent = datetime(2026, 11, 22, 12, 37)
    lines = make_slip(f"{header}: mow", sender="Amber", sent_at=sent, held=True)
    assert lines[0].text == "WEEKEND HOUSE CHORES  Sun 22 Nov 12:37 PM (held)"
    assert len(lines[0].text) <= 48


def test_emoji_print_as_their_names_in_brackets() -> None:
    lines = make_slip("Prayer: Pray for Austin 🙏 pick up 📦", sender="Amber", sent_at=SENT)
    assert texts(lines)[2] == "Pray for Austin [folded hands] pick up [package]"


def test_smart_punctuation_becomes_plain_ascii_but_accents_stay() -> None:
    lines = make_slip("don’t forget the “blue” one — café", sender="Amber", sent_at=SENT)
    assert texts(lines)[2] == "don't forget the \"blue\" one - café"


def test_four_word_prefix_is_not_a_header() -> None:
    lines = make_slip("Get the new milk: oat", sender="James", sent_at=SENT)
    assert texts(lines)[0].startswith("NOTE ")


def test_three_word_prefix_up_to_twenty_chars_is_a_header() -> None:
    lines = make_slip("Pick up later: dry cleaning", sender="James", sent_at=SENT)
    assert texts(lines)[0].startswith("PICK UP LATER ")
    assert texts(lines)[2] == "dry cleaning"
