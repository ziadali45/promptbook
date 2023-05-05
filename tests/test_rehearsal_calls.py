"""Rehearsal calls: clash guard, attendance, reports."""

from __future__ import annotations

import sqlite3

from conftest import act, make_person, make_production, make_role, raises_code
from promptbook.rehearsal_calls import call_sheet, create_call, list_calls
from promptbook.rehearsals import schedule_rehearsal


def _rehearsal(db: sqlite3.Connection, production_id: int, **overrides: object) -> int:
    values: dict[str, object] = {
        "rehearsal_on": "2027-02-01",
        "starts_at": "10:00",
        "ends_at": "13:00",
        "called_by": "Sam",
        "venue": "Studio A",
    }
    values.update(overrides)
    return act(schedule_rehearsal, db, production_id, **values).id


def test_call_defaults_to_rehearsal_start(db: sqlite3.Connection) -> None:
    production = make_production(db)
    person = make_person(db)
    role = make_role(db, production.id)
    rehearsal_id = _rehearsal(db, production.id)
    call = act(create_call, db, rehearsal_id, person.id, role_id=role.id)
    assert call.status == "called"
    assert call.call_time == "10:00"
    assert list_calls(db, rehearsal_id).total == 1
    sheet = call_sheet(db, rehearsal_id)
    assert sheet[0]["person_code"] == "PER-ADA"
    assert sheet[0]["role_name"] == "Hamlet"


def test_double_booking_refused(db: sqlite3.Connection) -> None:
    production = make_production(db)
    person = make_person(db)
    first = _rehearsal(db, production.id)
    second = _rehearsal(db, production.id, starts_at="12:00", ends_at="15:00")
    act(create_call, db, first, person.id)
    with raises_code("person_double_booked"):
        act(create_call, db, second, person.id)
    later = _rehearsal(db, production.id, starts_at="14:00", ends_at="16:00")
    assert act(create_call, db, later, person.id).status == "called"


def test_role_from_other_production_refused(db: sqlite3.Connection) -> None:
    production = make_production(db)
    other = make_production(db, code="PROD-OTHELLO", title="Othello")
    person = make_person(db)
    role = make_role(db, other.id)
    rehearsal_id = _rehearsal(db, production.id)
    with raises_code("role_wrong_production"):
        act(create_call, db, rehearsal_id, person.id, role_id=role.id)
