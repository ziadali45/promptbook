"""Rehearsal calls: clash guard, attendance, reports."""

from __future__ import annotations

import sqlite3

from conftest import act, make_person, make_production, make_role, raises_code
from promptbook.rehearsal_calls import (
    attendance_summary,
    call_sheet,
    create_call,
    list_calls,
    person_calls,
    rehearsal_hours,
    set_call_status,
)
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


def test_attendance_and_hours(db: sqlite3.Connection) -> None:
    production = make_production(db)
    ada = make_person(db)
    ben = make_person(db, code="PER-BEN", name="Ben Okri")
    rehearsal_id = _rehearsal(db, production.id)
    ada_call = act(create_call, db, rehearsal_id, ada.id)
    ben_call = act(create_call, db, rehearsal_id, ben.id)
    act(set_call_status, db, ada_call.id, status="attended", arrived_at="09:55")
    late = act(set_call_status, db, ben_call.id, status="late", arrived_at="10:20")
    assert late.arrived_at == "10:20"
    summary = {row["status"]: row["calls"] for row in attendance_summary(db, production.id)}
    assert summary == {"attended": 1, "late": 1}
    hours = rehearsal_hours(db, production.id)
    assert [row["minutes"] for row in hours] == [180, 180]
    assert person_calls(db, ada.id)[0]["production_code"] == "PROD-HAMLET"


def test_absence_reason_and_terminal_states(db: sqlite3.Connection) -> None:
    production = make_production(db)
    person = make_person(db)
    rehearsal_id = _rehearsal(db, production.id)
    call = act(create_call, db, rehearsal_id, person.id)
    with raises_code("arrival_without_attendance"):
        act(set_call_status, db, call.id, status="absent", arrived_at="10:05")
    absent = act(
        set_call_status, db, call.id, status="absent", absence_reason="illness"
    )
    assert absent.absence_reason == "illness"
    excused = act(set_call_status, db, call.id, status="excused")
    assert excused.status == "excused"
    with raises_code("rehearsal_call_transition_invalid"):
        act(set_call_status, db, call.id, status="attended")
