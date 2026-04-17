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
