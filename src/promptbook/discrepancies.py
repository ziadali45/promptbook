"""Box office discrepancies: till differences, explained.

A discrepancy exists only when counted differs from
expected; explaining it needs a named person, and open
discrepancies stay on the finance handover until closed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import count_status, share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date

DISCREPANCY_STATUSES = ("open", "explained", "written_off")


@dataclass(frozen=True)
class Discrepancy(TimestampedRecord):
    performance_id: int
    reported_on: str
    expected_cents: int
    counted_cents: int
    explained_by: str
    status: str
    notes: str


_DISCREPANCIES = Family(
    "box_office_discrepancies", Discrepancy, "box_office_discrepancy"
)
get_discrepancy = _DISCREPANCIES.get
list_discrepancies = _DISCREPANCIES.child_lister(
    get_performance,
    "performance_id",
    "reported_on",
    status_choices=DISCREPANCY_STATUSES,
)


def report_discrepancy(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    reported_on: str,
    expected_cents: int,
    counted_cents: int,
    now: Stamp = None,
) -> Discrepancy:
    """Report a till difference for one performance."""
    performance = get_performance(conn, performance_id)
    if expected_cents < 0 or counted_cents < 0:
        raise validation("discrepancy_amounts", "amounts cannot be negative")
    if expected_cents == counted_cents:
        raise conflict("discrepancy_none", "counted equals expected")
    return _DISCREPANCIES.create(
        conn,
        {
            "performance_id": performance.id,
            "reported_on": parse_date("reported_on", reported_on).isoformat(),
            "expected_cents": expected_cents,
            "counted_cents": counted_cents,
            "status": "open",
        },
        actor,
        now,
    )


def explain_discrepancy(
    conn: Conn,
    discrepancy_id: int,
    *,
    actor: str,
    write_off: bool = False,
    now: Stamp = None,
) -> Discrepancy:
    """Explain a discrepancy, or write it off with a name."""
    discrepancy = get_discrepancy(conn, discrepancy_id)
    if discrepancy.status != "open":
        raise conflict("discrepancy_closed", "discrepancy already closed")
    return _DISCREPANCIES.update(
        conn,
        discrepancy_id,
        {
            "status": "written_off" if write_off else "explained",
            "explained_by": actor,
        },
        actor,
        now,
    )


def discrepancy_summary(conn: Conn) -> dict[str, Any]:
    """Open and explained till differences across performances."""
    discrepancy_rows = query_dicts(
        conn,
        "SELECT expected_cents, counted_cents, status"
        " FROM box_office_discrepancies",
        (),
    )
    open_rows = [row for row in discrepancy_rows if row["status"] == "open"]
    return {
        "discrepancies": len(discrepancy_rows),
        "open": len(open_rows),
        "explained": count_status(discrepancy_rows, "explained"),
        "open_variance_cents": sum(
            int(row["counted_cents"]) - int(row["expected_cents"])
            for row in open_rows
        ),
        "explained_bp": share_bp(
            len(discrepancy_rows) - len(open_rows), len(discrepancy_rows)
        ),
    }
