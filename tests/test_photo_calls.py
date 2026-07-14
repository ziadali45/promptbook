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
