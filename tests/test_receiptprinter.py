from datetime import datetime

from receiptprinter import slip

SENT = datetime(2026, 11, 2, 14, 37)
RULE = "-" * 48



def test_header_before_colon_space_becomes_uppercase_header() -> None:
    assert slip("To-do: buy milk", sender="James", sent_at=SENT) == [
        "TO-DO                          Mon 2 Nov 2:37 PM",
        RULE,
        "buy milk",
        RULE,
        "texted from James",
    ]


def test_message_without_header_gets_NOTE_and_keeps_all_text() -> None:
    lines = slip("call dentist at 3:30", sender="Amber", sent_at=SENT)
    assert lines[0].startswith("NOTE ")
    assert lines[2] == "call dentist at 3:30"


def test_long_text_before_colon_is_not_a_header() -> None:
    text = "Ask Professor Okafor whether chapter 3: methods needs data"
    lines = slip(text, sender="James", sent_at=SENT)
    assert lines[0].startswith("NOTE ")
    assert " ".join(lines[2:-2]) == text


def test_body_wraps_at_word_boundaries_within_48_columns() -> None:
    text = (
        "Email Professor Okafor about moving my thesis committee meeting "
        "to the week after Thanksgiving"
    )
    lines = slip(text, sender="James", sent_at=SENT)
    assert lines[2:-2] == [
        "Email Professor Okafor about moving my thesis",
        "committee meeting to the week after Thanksgiving",  # exactly 48: fits
    ]


def test_typed_line_breaks_and_blank_lines_are_kept() -> None:
    lines = slip("Groceries: eggs\nbread\n\noat milk", sender="Amber", sent_at=SENT)
    assert lines[2:-2] == ["eggs", "bread", "", "oat milk"]


def test_word_longer_than_a_line_is_hard_broken() -> None:
    url = "https://example.com/" + "a" * 60
    lines = slip(f"Read: {url}", sender="James", sent_at=SENT)
    assert lines[2:-2] == [url[:48], url[48:]]



def test_longest_header_with_longest_time_fits_one_line() -> None:
    header = "Weekend house chores"  # 20 chars, 3 words: the limit
    sent = datetime(2026, 11, 22, 12, 37)
    lines = slip(f"{header}: mow", sender="Amber", sent_at=sent)
    assert lines[0] == "WEEKEND HOUSE CHORES         Sun 22 Nov 12:37 PM"
    assert len(lines[0]) <= 48


def test_emoji_print_as_their_names_in_brackets() -> None:
    lines = slip("Prayer: Pray for Austin 🙏 pick up 📦", sender="Amber", sent_at=SENT)
    assert lines[2] == "Pray for Austin [folded hands] pick up [package]"


def test_smart_punctuation_becomes_plain_ascii_but_accents_stay() -> None:
    lines = slip("don’t forget the “blue” one — café", sender="Amber", sent_at=SENT)
    assert lines[2] == "don't forget the \"blue\" one - café"


def test_four_word_prefix_is_not_a_header() -> None:
    lines = slip("Get the new milk: oat", sender="James", sent_at=SENT)
    assert lines[0].startswith("NOTE ")


def test_three_word_prefix_up_to_twenty_chars_is_a_header() -> None:
    lines = slip("Pick up later: dry cleaning", sender="James", sent_at=SENT)
    assert lines[0].startswith("PICK UP LATER ")
    assert lines[2] == "dry cleaning"
