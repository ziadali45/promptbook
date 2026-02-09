"""Prop repairs: faults reported and fixed.

A broken prop is a show risk until the repair closes.
The register keeps fault, repairer, cost, and time
out of service in one place.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.props import get_prop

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
