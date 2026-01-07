"""Box office floats: cash counted after the house closes.

Each performance gets one count: the opening float,
the cash takings the till claims, and what was
actually in the drawer. The variance is where cash
handling problems show up first.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance

STATUSES = ("counted", "reconciled", "disputed")


@dataclass(frozen=True)
class BoxOfficeFloat(TimestampedRecord):
    performance_id: int
    opening_float_cents: int
    cash_takings_cents: int
    counted_cents: int
    counted_by: str
    counted_on: str
    status: str
    notes: str


_FLOATS = Family("box_office_floats", BoxOfficeFloat, "box_office_float")
get_box_float = _FLOATS.get
list_box_floats = _FLOATS.child_lister(
    get_performance, "performance_id", "counted_on", status_choices=STATUSES
)
