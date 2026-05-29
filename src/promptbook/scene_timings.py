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
