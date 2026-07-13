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
