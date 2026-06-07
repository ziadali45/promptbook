"""Performance crew calls: departments called, crew arrived.

Each department is called once per performance; arrivals
cannot exceed the headcount called, and the summary shows
which departments are still short before curtain.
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

DEPARTMENTS = ("stage", "lighting", "sound", "wardrobe", "props", "fly")
CREW_STATUSES = ("called", "complete", "short")


@dataclass(frozen=True)
class CrewCall(TimestampedRecord):
    performance_id: int
    department: str
    call_at: str
    headcount: int
    arrived_count: int
    status: str
    notes: str


_CALLS = Family("performance_crew_calls", CrewCall, "crew_call")
get_crew_call = _CALLS.get
