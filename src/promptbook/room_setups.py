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
    get_rehearsal, "rehearsal_id", "id", status_choices=SETUP_STATUSES
)


def plan_room_setup(
    conn: Conn,
    rehearsal_id: int,
    *,
    actor: str,
    layout: str = "thrust",
    chairs: int = 0,
    tables: int = 0,
    setup_minutes: int = 0,
    now: Stamp = None,
) -> RoomSetup:
    """Plan the room layout for one rehearsal."""
    rehearsal = get_rehearsal(conn, rehearsal_id)
    if layout not in LAYOUTS:
        raise validation("setup_layout", "unknown room layout")
    if chairs < 0 or tables < 0 or setup_minutes < 0:
        raise validation("setup_counts", "setup counts cannot be negative")
    existing = query_dicts(
        conn,
        "SELECT id FROM rehearsal_room_setups WHERE rehearsal_id = ?",
        (rehearsal.id,),
    )
    if existing:
        raise conflict("setup_planned", "rehearsal already has a setup")
    return _SETUPS.create(
        conn,
        {
            "rehearsal_id": rehearsal.id,
            "layout": layout,
            "chairs": chairs,
            "tables": tables,
            "setup_minutes": setup_minutes,
