"""Finance cash counts: the safe counted against the book.

A count by a named person, expected against counted;
variances flag for a second count rather than being
written into the ledger unexplained.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import count_status, share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date

COUNT_STATUSES = ("counted", "flagged", "verified")


@dataclass(frozen=True)
class CashCount(TimestampedRecord):
    counted_on: str
    counted_by: str
    expected_cents: int
    counted_cents: int
    status: str
    notes: str


_COUNTS = Family("finance_cash_counts", CashCount, "cash_count")
get_cash_count = _COUNTS.get
list_cash_counts = _COUNTS.lister(
    "counted_on", "status", COUNT_STATUSES, active=False
)
