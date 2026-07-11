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
            "status": "planned",
        },
        actor,
        now,
    )


def advance_room_setup(
    conn: Conn,
    setup_id: int,
    *,
    actor: str,
    strike: bool = False,
    now: Stamp = None,
) -> RoomSetup:
    """Mark a setup ready, then struck after the rehearsal."""
    setup = get_room_setup(conn, setup_id)
    if strike and setup.status != "ready":
        raise conflict("setup_not_ready", "setup is not ready to strike")
    if not strike and setup.status != "planned":
        raise conflict("setup_not_planned", "setup is not planned")
    return _SETUPS.update(
        conn,
        setup_id,
        {"status": "struck" if strike else "ready"},
        actor,
        now,
    )


def room_setup_summary(conn: Conn, production_id: int) -> dict[str, Any]:
    """Setup labour across a production's rehearsals."""
    setup_rows = query_dicts(
        conn,
        "SELECT s.layout, s.setup_minutes, s.status"
        " FROM rehearsal_room_setups s"
        " JOIN rehearsals r ON r.id = s.rehearsal_id"
        " WHERE r.production_id = ?",
        (production_id,),
    )
    ready = sum(1 for row in setup_rows if row["status"] in ("ready", "struck"))
    return {
        "production_id": production_id,
        "setups": len(setup_rows),
        "by_layout": count_by(setup_rows, "layout", LAYOUTS),
        "setup_minutes": sum(int(row["setup_minutes"]) for row in setup_rows),
        "ready_bp": share_bp(ready, len(setup_rows)),
    }
