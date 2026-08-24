"""Costume laundry: cleaning runs between performances.

A costume sent out is unavailable until it returns;
the register tracks turnaround and cleaning cost so
wardrobe can plan around the laundry, not discover it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import count_status
from promptbook.costumes import get_costume
from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date
from promptbook.validation import clean_value

STATUSES = ("sent", "returned", "lost")


@dataclass(frozen=True)
class CostumeLaundry(TimestampedRecord):
    costume_id: int
    sent_on: str
    returned_on: str | None
    cost_cents: int
    cleaner: str
    status: str
    notes: str


_RUNS = Family("costume_laundry", CostumeLaundry, "costume_laundry")
get_laundry_run = _RUNS.get
list_laundry_runs = _RUNS.child_lister(
    get_costume, "costume_id", "sent_on", status_choices=STATUSES
)

_MONEY = ("money_cents", (0, 2_000_000_000, True))


def send_costume_laundry(
    conn: Conn,
    costume_id: int,
    *,
    actor: str,
    sent_on: str,
    cost_cents: Any = 0,
    cleaner: str = "",
    now: Stamp = None,
) -> CostumeLaundry:
    """Send one costume out for cleaning, once at a time."""
    get_costume(conn, costume_id)
    open_run = conn.execute(
        "SELECT id FROM costume_laundry WHERE costume_id = ? AND status = 'sent'",
        (costume_id,),
    ).fetchone()
    if open_run is not None:
        raise conflict("costume_already_out", "costume is already at the laundry")
    return _RUNS.create(
        conn,
        {
            "costume_id": costume_id,
            "sent_on": parse_date("sent_on", sent_on).isoformat(),
            "returned_on": None,
            "cost_cents": int(clean_value("cost_cents", cost_cents, _MONEY)),
            "cleaner": cleaner.strip(),
            "status": "sent",
        },
        actor,
        now,
    )


def return_costume_laundry(
    conn: Conn,
    run_id: int,
    *,
    actor: str,
    returned_on: str,
    lost: bool = False,
    now: Stamp = None,
) -> CostumeLaundry:
    """Close a laundry run as returned or lost."""
    run = get_laundry_run(conn, run_id)
    if run.status != "sent":
        raise conflict("laundry_run_closed", "laundry run is already closed")
    day = parse_date("returned_on", returned_on)
    if day.isoformat() < run.sent_on:
        raise conflict("laundry_return_before_sent", "return cannot precede sending")
    return _RUNS.update(
        conn,
        run_id,
        {"status": "lost" if lost else "returned", "returned_on": day.isoformat()},
        actor,
        now,
    )


def laundry_turnaround(conn: Conn) -> dict[str, Any]:
    """Laundry volume, cost, and turnaround across costumes."""
    laundry_rows = query_dicts(
        conn,
        """
        SELECT sent_on, returned_on, cost_cents, status
        FROM costume_laundry
        """,
    )
    returned = [row for row in laundry_rows if row["status"] == "returned"]
    spans = [
        (
            parse_date("returned_on", str(row["returned_on"]))
            - parse_date("sent_on", str(row["sent_on"]))
        ).days
        for row in returned
    ]
    return {
        "runs": len(laundry_rows),
        "out_now": count_status(laundry_rows, "sent"),
        "lost": count_status(laundry_rows, "lost"),
        "cost_cents": sum(int(row["cost_cents"]) for row in laundry_rows),
        "average_turnaround_days": sum(spans) / len(spans) if spans else 0,
        "slowest_turnaround_days": max(spans) if spans else 0,
    }
