"""Stage door: sign in, sign out, in-building list."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance, make_person, refuses

from promptbook.stage_door import (
    sign_in_stage_door,
    sign_out_stage_door,
    stage_door_summary,
)


def test_stage_door_summary(db: sqlite3.Connection) -> None:
    _, door_performance = make_performance(db)
    first_person = make_person(db)
    second_person = make_person(db, code="PER-COVER", name="Cover Actor")
    first = act(
        sign_in_stage_door,
        db,
        door_performance,
        first_person.id,
        signed_in_at="18:05",
    )
    act(
        sign_in_stage_door,
        db,
        door_performance,
        second_person.id,
        signed_in_at="18:20",
    )
    refuses(
        "stage_door_already_in",
        sign_in_stage_door,
        db,
        door_performance,
        first_person.id,
        signed_in_at="18:30",
    )
    act(sign_out_stage_door, db, first.id, signed_out_at="22:40")
    summary = stage_door_summary(db, door_performance)
    assert summary["signins"] == 2
    assert summary["in_building"] == 1
    assert summary["earliest_signin"] == "18:05"
    assert summary["latest_signin"] == "18:20"
