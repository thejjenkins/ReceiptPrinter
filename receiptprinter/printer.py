"""The receipt printer: Printer Problems, and the ESC/POS-over-USB adapter."""

from enum import Enum
from typing import Any, Protocol

from receiptprinter.slip import Line


class Problem(Enum):
    """A Printer Problem (see GLOSSARY.md). The value is how a warning describes it."""

    OUT_OF_PAPER = "Printer is out of paper"
    COVER_OPEN = "Printer's cover is open"
    CUTTER_ERROR = "Printer's paper cutter is jammed"
    PRINTER_ERROR = "Printer is reporting an error"
    OFFLINE = "Printer is offline or unplugged"


class PrinterFailed(Exception):
    """Printing a Slip failed part-way; carries the Problem as best we know it."""

    def __init__(self, problem: Problem) -> None:
        super().__init__(problem.value)
        self.problem = problem


class Printer(Protocol):
    def problem(self) -> Problem | None:
        """Ask the printer, without printing anything, whether it can print."""
        ...

    def print_slip(self, lines: list[Line]) -> None:
        """Print and cut one Slip. Raises PrinterFailed if it could not."""
        ...


# ESC/POS real-time status: DLE EOT n. Bit meanings per Epson's ESC/POS reference.
_DLE_EOT = b"\x10\x04"
_ONLINE_OFFLINE = 0x08  # n=1: printer is offline
_OFFLINE_COVER_OPEN = 0x04  # n=2: cover is open
_ERROR_CUTTER = 0x08  # n=3: autocutter error
_ERROR_ANY = 0x20 | 0x40  # n=3: unrecoverable / auto-recoverable error
_PAPER_END = 0x20 | 0x40  # n=4: roll paper end sensor


def decode_status(online: bytes, offline: bytes, error: bytes, paper: bytes) -> Problem | None:
    """Turn the four DLE EOT responses into the Problem they describe, if any.
    An empty response means the printer did not answer."""
    if not (online and offline and error and paper):
        return Problem.OFFLINE
    if paper[0] & _PAPER_END:
        return Problem.OUT_OF_PAPER
    if offline[0] & _OFFLINE_COVER_OPEN:
        return Problem.COVER_OPEN
    if error[0] & _ERROR_CUTTER:
        return Problem.CUTTER_ERROR
    if error[0] & _ERROR_ANY:
        return Problem.PRINTER_ERROR
    if online[0] & _ONLINE_OFFLINE:
        return Problem.OFFLINE
    return None


class EscposUsbPrinter:
    """Adapter for a USB ESC/POS printer. Opens a fresh connection per call so that
    unplugging and replugging the printer recovers on its own.

    Untested against real hardware: verify with a first Slip and by pulling the paper.
    """

    def __init__(self, vendor_id: int, product_id: int, in_ep: int = 0x82, out_ep: int = 0x01):
        self._args = dict(idVendor=vendor_id, idProduct=product_id, in_ep=in_ep, out_ep=out_ep)

    def _connect(self) -> Any:
        from escpos.printer import Usb

        return Usb(timeout=2000, **self._args)

    def problem(self) -> Problem | None:
        try:
            p = self._connect()
            try:
                responses = [bytes(p.query_status(_DLE_EOT + bytes([n]))) for n in (1, 2, 3, 4)]
            finally:
                p.close()
        except Exception:
            return Problem.OFFLINE
        return decode_status(*responses)

    def print_slip(self, lines: list[Line]) -> None:
        try:
            p = self._connect()
            try:
                for line in lines:
                    p.set(align=line.align, bold=line.bold, normal_textsize=True)
                    p.textln(line.text)
                p.set(align="left", bold=False)
                p.cut()
            finally:
                p.close()
        except Exception as e:
            raise PrinterFailed(self.problem() or Problem.PRINTER_ERROR) from e
