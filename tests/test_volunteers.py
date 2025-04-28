"""Volunteers and shifts."""

from __future__ import annotations

import sqlite3

from conftest import act, make_production
from promptbook.volunteers import (
    Volunteer,
    get_volunteer,
    list_shifts,
    list_volunteers,
    register_volunteer,
    schedule_shift,
    set_shift_status,
    set_volunteer_status,
)


def _usher(conn: sqlite3.Connection) -> Volunteer:
    volunteer = act(
        register_volunteer,
        conn,
        code="VOL-USHER",
        name="Uma Usher",
        email="uma@example.org",
        skills="front of house",
        joined_on="2027-01-10",
    )
    return act(set_volunteer_status, conn, volunteer.id, status="active")


def test_volunteer_shift_flow(db: sqlite3.Connection) -> None:
    usher = _usher(db)
    assert usher.schedulable
    hamlet = make_production(db)
    shift = act(
        schedule_shift,
        db,
        usher.id,
        production_id=hamlet.id,
        shift_on="2027-03-01",
        role="usher",
        minutes=180,
    )
    assert shift.hours == 3.0
    worked = act(set_shift_status, db, shift.id, status="worked")
    assert worked.status == "worked"
    assert list_shifts(db, usher.id, status="worked").total == 1
    assert list_volunteers(db, status="active").total == 1
    assert get_volunteer(db, usher.id).code == "VOL-USHER"
