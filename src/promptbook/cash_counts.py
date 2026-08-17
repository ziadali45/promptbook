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


def record_cash_count(
    conn: Conn,
    *,
    actor: str,
    counted_on: str,
    counted_by: str,
    expected_cents: int,
    counted_cents: int,
    now: Stamp = None,
) -> CashCount:
    """Record a safe count against the expected balance."""
    if not counted_by.strip():
        raise validation("count_counter", "counter is required")
    if expected_cents < 0 or counted_cents < 0:
        raise validation("count_amounts", "amounts cannot be negative")
    variance = counted_cents - expected_cents
    return _COUNTS.create(
        conn,
        {
            "counted_on": parse_date("counted_on", counted_on).isoformat(),
            "counted_by": counted_by.strip(),
            "expected_cents": expected_cents,
            "counted_cents": counted_cents,
            "status": "flagged" if variance else "counted",
        },
        actor,
        now,
    )


def verify_cash_count(
    conn: Conn, count_id: int, *, actor: str, now: Stamp = None
) -> CashCount:
    """Verify a cash count with a second pair of eyes."""
    count = get_cash_count(conn, count_id)
    if count.status == "verified":
        raise conflict("count_verified", "cash count already verified")
    if actor == count.counted_by:
        raise conflict("count_self", "counter cannot verify their own count")
    return _COUNTS.update(conn, count_id, {"status": "verified"}, actor, now)


def cash_count_summary(conn: Conn) -> dict[str, Any]:
    """Cash count variances and verification coverage."""
    count_rows = query_dicts(
        conn,
        "SELECT expected_cents, counted_cents, status"
        " FROM finance_cash_counts",
        (),
    )
    verified = count_status(count_rows, "verified")
    return {
        "counts": len(count_rows),
        "flagged": count_status(count_rows, "flagged"),
        "verified": verified,
        "variance_cents": sum(
            int(row["counted_cents"]) - int(row["expected_cents"])
            for row in count_rows
        ),
        "verified_bp": share_bp(verified, len(count_rows)),
    }
