"""Rehearsal planning depth: load, rest, and clashes."""

from __future__ import annotations

import sqlite3

from conftest import act, make_production
from promptbook.rehearsals import rehearsal_load, rehearsal_minutes, schedule_rehearsal


def _call(db: sqlite3.Connection, production_id: int, day: str) -> int:
    rehearsal = act(
        schedule_rehearsal,
        db,
        production_id,
        rehearsal_on=day,
        starts_at="10:00",
        ends_at="13:00",
        called_by="director",
        venue="Studio A",
    )
    return int(rehearsal.id)


def test_rehearsal_load_groups_by_week(db: sqlite3.Connection) -> None:
    show = make_production(db)
    first = _call(db, show.id, "2027-02-01")
    _call(db, show.id, "2027-02-03")
    _call(db, show.id, "2027-02-08")
    assert rehearsal_minutes(db, first) == 180
    load = rehearsal_load(db, show.id)
    assert [row["minutes"] for row in load] == [360, 180]
    assert load[0]["days_called"] == 2
