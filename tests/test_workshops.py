"""Workshops and enrolments."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.workshops import (
    create_workshop,
    enrol,
    facilitator_load,
    list_enrolments,
    workshop_summary,
)


def test_enrolment_capacity_guard(db: sqlite3.Connection) -> None:
    class_ = act(
        create_workshop,
        db,
        code="WS-VOICE",
        title="Voice for Actors",
        facilitator="Rae",
        session_on="2027-03-15",
        starts_at="10:00",
        ends_at="13:00",
        capacity=3,
        fee_cents=2500,
    )
    pair = act(enrol, db, class_.id, name="Kim", places=2, paid_cents=5000)
    assert pair.status == "booked"
    with raises_code("workshop_full"):
        act(enrol, db, class_.id, name="Lee", places=2)
    single = act(enrol, db, class_.id, name="Lee", places=1)
    assert single.places == 1
    assert len(list_enrolments(db, class_.id).items) == 2


def test_workshop_window_guard(db: sqlite3.Connection) -> None:
    with raises_code("workshop_window_invalid"):
        act(
            create_workshop,
            db,
            code="WS-BAD",
            title="Backwards",
            session_on="2027-03-15",
            starts_at="13:00",
            ends_at="10:00",
        )


def test_summary_and_facilitator_load(db: sqlite3.Connection) -> None:
    movement = act(
        create_workshop,
        db,
        code="WS-MOVE",
        title="Movement",
        facilitator="Rae",
        session_on="2027-04-10",
        starts_at="10:00",
        ends_at="12:00",
        capacity=10,
        fee_cents=2000,
    )
    act(enrol, db, movement.id, name="Kim", places=2, paid_cents=4000)
    rows = workshop_summary(db, since="2027-04-01", until="2027-04-30")
    assert rows[0]["booked_places"] == 2
    assert rows[0]["paid_cents"] == 4000
    load = facilitator_load(db, since="2027-04-01", until="2027-04-30")
    assert load[0]["facilitator"] == "Rae"
    assert load[0]["sessions"] == 1
    with raises_code("window_inverted"):
        workshop_summary(db, since="2027-04-30", until="2027-04-01")
