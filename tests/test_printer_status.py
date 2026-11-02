"""Decoding ESC/POS real-time status (DLE EOT 1-4) into a Printer Problem.

Expected bits come from Epson's ESC/POS reference for DLE EOT; bits 1 and 4 are
always set (0x12) in every response.
"""

from receiptprinter.printer import Problem, decode_status

OK = b"\x12"


def test_healthy_printer_has_no_problem() -> None:
    assert decode_status(online=OK, offline=OK, error=OK, paper=OK) is None


def test_paper_near_end_is_not_yet_a_problem() -> None:
    assert decode_status(online=OK, offline=OK, error=OK, paper=b"\x1e") is None


def test_paper_end_is_out_of_paper_even_though_printer_also_reports_offline() -> None:
    assert (
        decode_status(online=b"\x1a", offline=b"\x32", error=OK, paper=b"\x72")
        is Problem.OUT_OF_PAPER
    )


def test_cover_open() -> None:
    assert (
        decode_status(online=b"\x1a", offline=b"\x16", error=OK, paper=OK)
        is Problem.COVER_OPEN
    )


def test_autocutter_error() -> None:
    assert (
        decode_status(online=b"\x1a", offline=b"\x52", error=b"\x1a", paper=OK)
        is Problem.CUTTER_ERROR
    )


def test_unrecoverable_error_without_a_named_cause() -> None:
    assert (
        decode_status(online=b"\x1a", offline=b"\x52", error=b"\x32", paper=OK)
        is Problem.PRINTER_ERROR
    )


def test_no_answer_means_offline() -> None:
    assert decode_status(online=b"", offline=b"", error=b"", paper=b"") is Problem.OFFLINE


def test_offline_bit_with_no_other_cause_is_offline() -> None:
    assert decode_status(online=b"\x1a", offline=OK, error=OK, paper=OK) is Problem.OFFLINE
