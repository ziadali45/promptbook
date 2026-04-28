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
list_late_arrivals = _ARRIVALS.child_lister(
    get_rehearsal, "rehearsal_id", "minutes_late", status_choices=LATE_STATUSES
)


def record_late_arrival(
    conn: Conn,
    rehearsal_id: int,
    person_id: int,
    *,
    actor: str,
    minutes_late: int,
    reason: str = "transport",
    now: Stamp = None,
) -> LateArrival:
    """Record one person's late arrival at a rehearsal."""
    rehearsal = get_rehearsal(conn, rehearsal_id)
    latecomer = get_person(conn, person_id)
    if reason not in LATE_REASONS:
        raise validation("late_reason", "unknown late reason")
    if minutes_late < 1:
        raise validation("late_minutes", "minutes late must be positive")
    existing = query_dicts(
        conn,
        "SELECT id FROM rehearsal_late_arrivals WHERE rehearsal_id = ?"
        " AND person_id = ?",
        (rehearsal.id, latecomer.id),
    )
    if existing:
        raise conflict("late_recorded", "arrival already recorded")
    return _ARRIVALS.create(
        conn,
        {
            "rehearsal_id": rehearsal.id,
            "person_id": latecomer.id,
            "minutes_late": minutes_late,
