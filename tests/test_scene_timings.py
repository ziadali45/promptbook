"""Scene timings: stopwatch records and overrun totals."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, refuses

from promptbook.productions import Production
from promptbook.rehearsals import schedule_rehearsal
from promptbook.scene_timings import (
    lock_scene_timing,
    record_scene_timing,
    scene_timing_summary,
)
from promptbook.scenes import create_scene


def test_scene_timing_summary(db: sqlite3.Connection, show: Production) -> None:
    run_through = act(
        schedule_rehearsal,
        db,
        show.id,
        rehearsal_on="2027-02-25",
        starts_at="18:00",
        ends_at="21:00",
        called_by="director",
    )
    battlements = act(
        create_scene,
        db,
        show.id,
        act_number=1,
        scene_number=1,
        title="Battlements",
        estimated_minutes=10,
    )
    timing = act(
        record_scene_timing,
        db,
        run_through.id,
        battlements.id,
        timed_seconds=720,
        target_seconds=600,
    )
    refuses(
        "timing_recorded",
        record_scene_timing,
        db,
        run_through.id,
        battlements.id,
        timed_seconds=700,
    )
    refuses(
        "timing_seconds",
        record_scene_timing,
        db,
        run_through.id,
        battlements.id,
        timed_seconds=0,
    )
    act(lock_scene_timing, db, timing.id)
    refuses("timing_locked", lock_scene_timing, db, timing.id)
    summary = scene_timing_summary(db, run_through.id)
    assert summary["timed_seconds"] == 720
    assert summary["overrun_seconds"] == 120
    assert summary["scenes_over"] == 1
    assert summary["locked_bp"] == 10000
