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
            "reason": reason,
            "status": "recorded",
        },
        actor,
        now,
    )


def excuse_late_arrival(
    conn: Conn,
    arrival_id: int,
    *,
    actor: str,
    warn: bool = False,
    now: Stamp = None,
) -> LateArrival:
    """Excuse a late arrival, or warn the latecomer."""
    arrival = get_late_arrival(conn, arrival_id)
    if arrival.status != "recorded":
        raise conflict("late_decided", "late arrival already decided")
    return _ARRIVALS.update(
        conn,
        arrival_id,
        {
            "status": "warned" if warn else "excused",
            "excused": 0 if warn else 1,
        },
        actor,
        now,
    )


def late_arrival_summary(conn: Conn, production_id: int) -> dict[str, Any]:
    """Unexcused lateness across a production's rehearsals."""
    late_rows = query_dicts(
        conn,
        "SELECT l.minutes_late, l.excused, l.reason"
        " FROM rehearsal_late_arrivals l"
        " JOIN rehearsals r ON r.id = l.rehearsal_id"
        " WHERE r.production_id = ?",
        (production_id,),
    )
    unexcused = [row for row in late_rows if not int(row["excused"])]
    return {
        "production_id": production_id,
        "late_arrivals": len(late_rows),
        "unexcused": len(unexcused),
        "unexcused_minutes": sum(int(row["minutes_late"]) for row in unexcused),
        "worst_minutes": max(
            (int(row["minutes_late"]) for row in late_rows), default=0
        ),
        "excused_share_bp": share_bp(
            len(late_rows) - len(unexcused), len(late_rows)
        ),
    }
