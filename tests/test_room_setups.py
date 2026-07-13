"""Room setups: planning, readiness, labour totals."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, refuses

from promptbook.productions import Production
from promptbook.rehearsals import schedule_rehearsal
from promptbook.room_setups import (
    advance_room_setup,
    plan_room_setup,
    room_setup_summary,
)


def test_room_setup_summary(db: sqlite3.Connection, show: Production) -> None:
    evening = act(
        schedule_rehearsal,
        db,
        show.id,
        rehearsal_on="2027-02-26",
        starts_at="18:00",
        ends_at="21:00",
        called_by="director",
    )
    setup = act(
        plan_room_setup,
        db,
        evening.id,
        layout="thrust",
        chairs=20,
        tables=2,
        setup_minutes=35,
    )
    refuses("setup_planned", plan_room_setup, db, evening.id, layout="studio")
    refuses("setup_not_ready", advance_room_setup, db, setup.id, strike=True)
    act(advance_room_setup, db, setup.id)
    refuses("setup_not_planned", advance_room_setup, db, setup.id)
    act(advance_room_setup, db, setup.id, strike=True)
    summary = room_setup_summary(db, show.id)
    assert summary["setups"] == 1
    assert summary["by_layout"]["thrust"] == 1
    assert summary["setup_minutes"] == 35
    assert summary["ready_bp"] == 10000
