"""Headset loans: access equipment per performance.

Hearing-loop and audio-description headsets go out
against a deposit; unreturned units are chased before
the next accessible performance.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import count_by, count_status
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.validation import clean_value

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

_MONEY = ("money_cents", (0, 2_000_000_000, True))


def loan_headset(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    headset_number: str,
    borrower: str = "",
    kind: str = "hearing_loop",
    deposit_cents: Any = 0,
    now: Stamp = None,
) -> HeadsetLoan:
    """Loan one access headset for a performance."""
    get_performance(conn, performance_id)
    if not headset_number.strip():
        raise validation("headset_number_empty", "headset number is required")
    if kind not in KINDS:
        raise validation("headset_kind", "unknown headset kind")
    out = conn.execute(
        """
        SELECT id FROM headset_loans
        WHERE performance_id = ? AND headset_number = ? AND status = 'loaned'
        """,
        (performance_id, headset_number.strip()),
    ).fetchone()
    if out is not None:
        raise conflict("headset_already_out", "headset is already on loan")
    return _LOANS.create(
        conn,
        {
            "performance_id": performance_id,
            "headset_number": headset_number.strip(),
            "borrower": borrower.strip(),
            "kind": kind,
            "deposit_cents": int(clean_value("deposit_cents", deposit_cents, _MONEY)),
            "status": "loaned",
        },
        actor,
        now,
    )


def return_headset(
    conn: Conn,
    loan_id: int,
    *,
    actor: str,
    returned: bool = True,
    now: Stamp = None,
) -> HeadsetLoan:
    """Mark a headset returned or unreturned after the show."""
    loan = get_headset_loan(conn, loan_id)
    if loan.status != "loaned":
        raise conflict("headset_loan_closed", "loan is already settled")
    return _LOANS.update(
        conn,
        loan_id,
        {"status": "returned" if returned else "unreturned"},
        actor,
        now,
    )


def headset_loan_summary(conn: Conn, performance_id: int) -> dict[str, Any]:
    """Loans by kind, deposits held, and unreturned units."""
    headset_rows = query_dicts(
        conn,
        """
        SELECT kind, deposit_cents, status
        FROM headset_loans
        WHERE performance_id = ?
        """,
        (performance_id,),
    )
    unreturned = [row for row in headset_rows if row["status"] == "unreturned"]
    by_kind = count_by(headset_rows, "kind", KINDS)
    return {
        "performance_id": performance_id,
        "loans": len(headset_rows),
        "by_kind": by_kind,
        "returned": count_status(headset_rows, "returned"),
        "unreturned": len(unreturned),
        "deposits_held_cents": sum(
            int(row["deposit_cents"]) for row in headset_rows if row["status"] == "loaned"
        ),
        "deposits_kept_cents": sum(int(row["deposit_cents"]) for row in unreturned),
    }
