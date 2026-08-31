"""Prop repairs: faults reported and fixed.

A broken prop is a show risk until the repair closes.
The register keeps fault, repairer, cost, and time
out of service in one place.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import count_status
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.props import get_prop
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date
from promptbook.validation import clean_value

STATUSES = ("reported", "repaired", "written_off")


@dataclass(frozen=True)
class PropRepair(TimestampedRecord):
    prop_id: int
    reported_on: str
    fault: str
    repaired_on: str | None
    cost_cents: int
    repairer: str
    status: str
    notes: str


_REPAIRS = Family("prop_repairs", PropRepair, "prop_repair")
get_prop_repair = _REPAIRS.get
list_prop_repairs = _REPAIRS.child_lister(
    get_prop, "prop_id", "reported_on", status_choices=STATUSES
)


def report_prop_repair(
    conn: Conn,
    prop_id: int,
    *,
    actor: str,
    reported_on: str,
    fault: str,
    repairer: str = "",
    now: Stamp = None,
) -> PropRepair:
    """Report a prop fault, one open repair at a time."""
    get_prop(conn, prop_id)
    if not fault.strip():
        raise validation("prop_fault_empty", "fault must not be empty")
    open_repair = conn.execute(
        "SELECT id FROM prop_repairs WHERE prop_id = ? AND status = 'reported'",
        (prop_id,),
    ).fetchone()
    if open_repair is not None:
        raise conflict("prop_repair_open", "prop already has an open repair")
    return _REPAIRS.create(
        conn,
        {
            "prop_id": prop_id,
            "reported_on": parse_date("reported_on", reported_on).isoformat(),
            "fault": fault.strip(),
            "repaired_on": None,
            "cost_cents": 0,
            "repairer": repairer.strip(),
            "status": "reported",
        },
        actor,
        now,
    )


_MONEY = ("money_cents", (0, 2_000_000_000, True))


def close_prop_repair(
    conn: Conn,
    repair_id: int,
    *,
    actor: str,
    repaired_on: str,
    cost_cents: Any = 0,
    written_off: bool = False,
    now: Stamp = None,
) -> PropRepair:
    """Close an open repair as repaired or written off."""
    repair = get_prop_repair(conn, repair_id)
    if repair.status != "reported":
        raise conflict("prop_repair_closed", "prop repair is already closed")
    day = parse_date("repaired_on", repaired_on)
    if day.isoformat() < repair.reported_on:
        raise conflict("repair_before_report", "repair cannot precede the report")
    return _REPAIRS.update(
        conn,
        repair_id,
        {
            "status": "written_off" if written_off else "repaired",
            "repaired_on": day.isoformat(),
            "cost_cents": int(clean_value("cost_cents", cost_cents, _MONEY)),
        },
        actor,
        now,
    )


def prop_repair_summary(conn: Conn) -> dict[str, Any]:
    """Repair volume, cost, and time out of service."""
    repair_rows = query_dicts(
        conn,
        """
        SELECT reported_on, repaired_on, cost_cents, status
        FROM prop_repairs
        """,
    )
    repaired = [row for row in repair_rows if row["status"] == "repaired"]
    spans = [
        (
            parse_date("repaired_on", str(row["repaired_on"]))
            - parse_date("reported_on", str(row["reported_on"]))
        ).days
        for row in repaired
    ]
    return {
        "repairs": len(repair_rows),
        "open_repairs": count_status(repair_rows, "reported"),
        "written_off": count_status(repair_rows, "written_off"),
        "cost_cents": sum(int(row["cost_cents"]) for row in repair_rows),
        "average_days_out": sum(spans) / len(spans) if spans else 0,
        "slowest_days_out": max(spans) if spans else 0,
    }
