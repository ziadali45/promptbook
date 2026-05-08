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
