"""Box office shifts: who held the till, and did it balance.

A shift opens with an expected take and closes with a
count; the variance is reported, never silently absorbed,
and one cashier cannot hold two open shifts at once.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_time

SHIFT_STATUSES = ("open", "closed", "disputed")


@dataclass(frozen=True)
class BoxOfficeShift(TimestampedRecord):
    performance_id: int
    cashier: str
    opened_at: str
    closed_at: str | None
    expected_cents: int
    counted_cents: int
    status: str
    notes: str


_SHIFTS = Family("box_office_shifts", BoxOfficeShift, "box_office_shift")
get_box_office_shift = _SHIFTS.get
list_box_office_shifts = _SHIFTS.child_lister(
    get_performance, "performance_id", "opened_at", status_choices=SHIFT_STATUSES
)


def open_box_office_shift(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    cashier: str,
    opened_at: str,
    expected_cents: int = 0,
    now: Stamp = None,
) -> BoxOfficeShift:
    """Open a cashier's shift for one performance."""
    performance = get_performance(conn, performance_id)
    if not cashier.strip():
        raise validation("shift_cashier", "cashier is required")
    if expected_cents < 0:
        raise validation("shift_expected", "expected take cannot be negative")
    open_shift = query_dicts(
        conn,
        "SELECT id FROM box_office_shifts WHERE performance_id = ?"
        " AND cashier = ? AND status = 'open'",
        (performance.id, cashier.strip()),
    )
    if open_shift:
        raise conflict("shift_already_open", "cashier already has an open shift")
    return _SHIFTS.create(
        conn,
        {
            "performance_id": performance.id,
            "cashier": cashier.strip(),
            "opened_at": parse_time("opened_at", opened_at),
            "expected_cents": expected_cents,
            "status": "open",
        },
        actor,
        now,
    )


def close_box_office_shift(
    conn: Conn,
    shift_id: int,
    *,
    actor: str,
    closed_at: str,
    counted_cents: int,
    now: Stamp = None,
) -> BoxOfficeShift:
    """Close a shift; a variance over 500 cents disputes it."""
    shift = get_box_office_shift(conn, shift_id)
    if shift.status != "open":
        raise conflict("shift_not_open", "shift is not open")
    if counted_cents < 0:
        raise validation("shift_counted", "counted take cannot be negative")
    variance = counted_cents - shift.expected_cents
    return _SHIFTS.update(
        conn,
        shift_id,
        {
            "closed_at": parse_time("closed_at", closed_at),
            "counted_cents": counted_cents,
            "status": "disputed" if abs(variance) > 500 else "closed",
        },
        actor,
        now,
    )


def shift_summary(conn: Conn, performance_id: int) -> dict[str, Any]:
    """Shift variances for one performance's box office."""
    shift_rows = query_dicts(
        conn,
        "SELECT status, expected_cents, counted_cents"
        " FROM box_office_shifts WHERE performance_id = ?",
        (performance_id,),
    )
    settled = [row for row in shift_rows if row["status"] != "open"]
    variance = sum(
        int(row["counted_cents"]) - int(row["expected_cents"]) for row in settled
    )
    return {
        "performance_id": performance_id,
        "shifts": len(shift_rows),
        "open_shifts": len(shift_rows) - len(settled),
        "disputed": sum(1 for row in shift_rows if row["status"] == "disputed"),
        "variance_cents": variance,
        "balanced_bp": share_bp(
            sum(1 for row in settled if row["status"] == "closed"), len(settled)
        ),
    }
