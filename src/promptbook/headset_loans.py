"""Headset loans: access equipment per performance.

Hearing-loop and audio-description headsets go out
against a deposit; unreturned units are chased before
the next accessible performance.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance

KINDS = ("hearing_loop", "audio_description", "captioning")
STATUSES = ("loaned", "returned", "unreturned", "faulty")


@dataclass(frozen=True)
class HeadsetLoan(TimestampedRecord):
    performance_id: int
    headset_number: str
    borrower: str
    kind: str
    deposit_cents: int
    status: str
    notes: str


_LOANS = Family("headset_loans", HeadsetLoan, "headset_loan")
get_headset_loan = _LOANS.get
list_headset_loans = _LOANS.child_lister(
    get_performance, "performance_id", "headset_number", status_choices=STATUSES
)
