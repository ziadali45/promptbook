"""Photo calls: planning, completion, coverage."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, refuses

from promptbook.photo_calls import (
    complete_photo_call,
    photo_call_summary,
    plan_photo_call,
)
from promptbook.productions import Production


def test_photo_call_summary(db: sqlite3.Connection, show: Production) -> None:
    refuses(
        "photo_scenes",
        plan_photo_call,
        db,
        show.id,
        called_on="2027-02-27",
        scenes_planned=0,
    )
    call = act(
        plan_photo_call,
        db,
        show.id,
        called_on="2027-02-27",
        photographer="lens",
        scenes_planned=10,
    )
    refuses("photo_empty", complete_photo_call, db, call.id, scenes_shot=0)
    act(complete_photo_call, db, call.id, scenes_shot=8)
    refuses("photo_closed", complete_photo_call, db, call.id, scenes_shot=8)
    summary = photo_call_summary(db, show.id)
    assert summary["scenes_planned"] == 10
    assert summary["scenes_shot"] == 8
    assert summary["coverage_bp"] == 8000
    assert summary["photographers"] == 1
