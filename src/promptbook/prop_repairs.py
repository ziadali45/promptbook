"""Prop repairs: faults reported and fixed.

A broken prop is a show risk until the repair closes.
The register keeps fault, repairer, cost, and time
out of service in one place.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.props import get_prop
from promptbook.store import Conn, Stamp
from promptbook.timeutil import parse_date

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
            "notes": "",
        },
        actor,
        now,
    )
