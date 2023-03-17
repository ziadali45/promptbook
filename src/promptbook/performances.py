"""Performances: one production, one venue, one curtain time.

Capacity is snapshotted from the venue when the
performance is scheduled, so later venue edits do not
rewrite history for a show already on sale.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date, parse_time, parse_window
from promptbook.transitions import apply_status, check_transition
from promptbook.validation import FieldSpec, clean_fields
from promptbook.venues import get_venue

STATUSES = ("scheduled", "on_sale", "sold_out", "cancelled", "completed")
TRANSITIONS = {
    "scheduled": ("on_sale", "cancelled"),
    "on_sale": ("sold_out", "cancelled", "completed"),
    "sold_out": ("on_sale", "cancelled", "completed"),
    "cancelled": (),
    "completed": (),
}


@dataclass(frozen=True)
class Performance(TimestampedRecord):
    production_id: int
    venue_id: int
    performance_on: str
    starts_at: str
    doors_at: str | None
    running_minutes: int
    interval_minutes: int
    status: str
    capacity: int
    notes: str


_PERFORMANCES = Family("performances", Performance, "performance")
_SPECS: dict[str, FieldSpec] = {
    "running_minutes": ("int", (1, 1440, False)),
    "interval_minutes": ("int", (0, 240, False)),
    "capacity": ("int", (0, 100000, False)),
    "notes": ("optional_text", 500),
}

get_performance = _PERFORMANCES.get
list_performances = _PERFORMANCES.child_lister(
    get_production, "production_id", "performance_on",
    status_choices=STATUSES,
)


