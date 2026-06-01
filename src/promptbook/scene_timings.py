"""Rehearsal scene timings: where the running time goes.

Each timing compares a scene's stopwatch against its
target; the summary shows total overrun so cuts land on
the scenes actually eating the evening.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.rehearsals import get_rehearsal
from promptbook.scenes import get_scene
from promptbook.store import Conn, Stamp, query_dicts

TIMING_STATUSES = ("timed", "locked")


@dataclass(frozen=True)
class SceneTiming(TimestampedRecord):
    rehearsal_id: int
    scene_id: int
    timed_seconds: int
    target_seconds: int
    status: str
    notes: str


_TIMINGS = Family("rehearsal_scene_timings", SceneTiming, "scene_timing")
get_scene_timing = _TIMINGS.get
list_scene_timings = _TIMINGS.child_lister(
    get_rehearsal, "rehearsal_id", "scene_id", status_choices=TIMING_STATUSES
)


def record_scene_timing(
    conn: Conn,
    rehearsal_id: int,
    scene_id: int,
    *,
    actor: str,
    timed_seconds: int,
    target_seconds: int = 0,
    now: Stamp = None,
) -> SceneTiming:
    """Record one scene's stopwatch time in a rehearsal."""
    rehearsal = get_rehearsal(conn, rehearsal_id)
    scene = get_scene(conn, scene_id)
    if timed_seconds < 1:
        raise validation("timing_seconds", "timed seconds must be positive")
    if target_seconds < 0:
        raise validation("timing_target", "target cannot be negative")
    existing = query_dicts(
        conn,
        "SELECT id FROM rehearsal_scene_timings WHERE rehearsal_id = ?"
        " AND scene_id = ?",
        (rehearsal.id, scene.id),
    )
    if existing:
        raise conflict("timing_recorded", "scene already timed here")
    return _TIMINGS.create(
        conn,
        {
            "rehearsal_id": rehearsal.id,
            "scene_id": scene.id,
            "timed_seconds": timed_seconds,
            "target_seconds": target_seconds,
            "status": "timed",
        },
        actor,
        now,
    )


def lock_scene_timing(
    conn: Conn, timing_id: int, *, actor: str, now: Stamp = None
) -> SceneTiming:
    """Lock a timing once the director accepts the pace."""
    timing = get_scene_timing(conn, timing_id)
    if timing.status != "timed":
        raise conflict("timing_locked", "scene timing already locked")
    return _TIMINGS.update(conn, timing_id, {"status": "locked"}, actor, now)


def scene_timing_summary(conn: Conn, rehearsal_id: int) -> dict[str, Any]:
    """Total timed against target for one rehearsal."""
    timing_rows = query_dicts(
        conn,
        "SELECT timed_seconds, target_seconds, status"
        " FROM rehearsal_scene_timings WHERE rehearsal_id = ?",
        (rehearsal_id,),
    )
    timed_total = sum(int(row["timed_seconds"]) for row in timing_rows)
    target_total = sum(int(row["target_seconds"]) for row in timing_rows)
    over = [
        row
        for row in timing_rows
        if int(row["target_seconds"])
        and int(row["timed_seconds"]) > int(row["target_seconds"])
    ]
    return {
        "rehearsal_id": rehearsal_id,
        "scenes_timed": len(timing_rows),
        "timed_seconds": timed_total,
        "target_seconds": target_total,
        "overrun_seconds": timed_total - target_total,
        "scenes_over": len(over),
        "locked_bp": share_bp(
            sum(1 for row in timing_rows if row["status"] == "locked"),
            len(timing_rows),
        ),
    }
