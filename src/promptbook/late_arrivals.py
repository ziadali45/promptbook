"""Rehearsal late arrivals: punctuality without guesswork.

Minutes late and the reason are recorded per person per
rehearsal; excused arrivals stay visible but leave the
unexcused totals the stage manager reports on.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.rehearsals import get_rehearsal
from promptbook.store import Conn, Stamp, query_dicts

LATE_REASONS = ("transport", "work", "childcare", "illness", "other")
LATE_STATUSES = ("recorded", "excused", "warned")


@dataclass(frozen=True)
class LateArrival(TimestampedRecord):
    rehearsal_id: int
    person_id: int
    minutes_late: int
    reason: str
    excused: int
    status: str
    notes: str


_ARRIVALS = Family("rehearsal_late_arrivals", LateArrival, "late_arrival")
get_late_arrival = _ARRIVALS.get
