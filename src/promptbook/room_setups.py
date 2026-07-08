"""Rehearsal room setups: layout ready before the call.

One setup per rehearsal; chairs and tables are counted so
the room can be reset identically, and setup minutes feed
the stage management call sheet.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import count_by, share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.rehearsals import get_rehearsal
from promptbook.store import Conn, Stamp, query_dicts

LAYOUTS = ("thrust", "proscenium", "in_the_round", "traverse", "studio")
SETUP_STATUSES = ("planned", "ready", "struck")


@dataclass(frozen=True)
class RoomSetup(TimestampedRecord):
    rehearsal_id: int
    layout: str
    chairs: int
    tables: int
    setup_minutes: int
    status: str
    notes: str


_SETUPS = Family("rehearsal_room_setups", RoomSetup, "room_setup")
get_room_setup = _SETUPS.get
list_room_setups = _SETUPS.child_lister(
