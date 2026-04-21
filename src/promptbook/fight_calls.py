"""Rehearsal fight calls: stage combat safety sessions.

A fight call cannot complete until weapons are checked
and a fight director is named; the summary shows how much
combat rehearsal a production has actually banked.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.rehearsals import get_rehearsal
from promptbook.store import Conn, Stamp, query_dicts

FIGHT_STATUSES = ("scheduled", "completed", "cancelled")


@dataclass(frozen=True)
class FightCall(TimestampedRecord):
    rehearsal_id: int
    fight_director: str
    participants: int
    weapons_checked: int
    duration_minutes: int
    status: str
    notes: str


_CALLS = Family("rehearsal_fight_calls", FightCall, "fight_call")
get_fight_call = _CALLS.get
list_fight_calls = _CALLS.child_lister(
    get_rehearsal, "rehearsal_id", "id", status_choices=FIGHT_STATUSES
)


def schedule_fight_call(
    conn: Conn,
    rehearsal_id: int,
    *,
    actor: str,
    fight_director: str = "",
    participants: int = 0,
    duration_minutes: int = 0,
    now: Stamp = None,
) -> FightCall:
    """Schedule a stage-combat call inside a rehearsal."""
    rehearsal = get_rehearsal(conn, rehearsal_id)
    if participants < 0 or duration_minutes < 0:
        raise validation("fight_call_size", "participants and minutes are counts")
    return _CALLS.create(
        conn,
        {
            "rehearsal_id": rehearsal.id,
            "fight_director": fight_director.strip(),
            "participants": participants,
            "duration_minutes": duration_minutes,
            "status": "scheduled",
        },
        actor,
        now,
    )


def complete_fight_call(
    conn: Conn,
    call_id: int,
    *,
    actor: str,
    weapons_checked: bool = False,
    now: Stamp = None,
) -> FightCall:
    """Complete a fight call once weapons are checked."""
    fight_call = get_fight_call(conn, call_id)
    if fight_call.status != "scheduled":
        raise conflict("fight_call_closed", "fight call is not scheduled")
    if not weapons_checked:
        raise conflict("fight_weapons", "weapons must be checked first")
    if not fight_call.fight_director:
        raise conflict("fight_director", "a fight director must be named")
    return _CALLS.update(
        conn,
        call_id,
        {"status": "completed", "weapons_checked": 1},
        actor,
        now,
