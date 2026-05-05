"""Late arrivals: recording, excusing, unexcused totals."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_person, refuses

from promptbook.late_arrivals import (
    excuse_late_arrival,
    late_arrival_summary,
    record_late_arrival,
)
from promptbook.productions import Production
from promptbook.rehearsals import schedule_rehearsal


def test_late_arrival_summary(db: sqlite3.Connection, show: Production) -> None:
    evening = act(
        schedule_rehearsal,
        db,
        show.id,
        rehearsal_on="2027-02-22",
        starts_at="18:00",
        ends_at="21:00",
        called_by="director",
    )
    actor_one = make_person(db)
    actor_two = make_person(db, code="PER-BEN", name="Ben")
    first = act(
        record_late_arrival,
        db,
        evening.id,
        actor_one.id,
        minutes_late=12,
        reason="transport",
