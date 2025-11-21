"""Rehearsal planning depth: load, rest, and clashes."""

from __future__ import annotations

import sqlite3

from conftest import act, make_production
from promptbook.people import Person
from promptbook.productions import Production
from promptbook.rehearsals import rehearsal_load, rehearsal_minutes, schedule_rehearsal


def _call(db: sqlite3.Connection, production_id: int, day: str) -> int:
    rehearsal = act(
        schedule_rehearsal,
        db,
        production_id,
        rehearsal_on=day,
        starts_at="10:00",
        ends_at="13:00",
        called_by="director",
        venue="Studio A",
    )
    return int(rehearsal.id)


def test_rehearsal_load_groups_by_week(db: sqlite3.Connection, show: Production) -> None:
    first = _call(db, show.id, "2027-02-01")
    _call(db, show.id, "2027-02-03")
    _call(db, show.id, "2027-02-08")
    assert rehearsal_minutes(db, first) == 180
    load = rehearsal_load(db, show.id)
    assert [row["minutes"] for row in load] == [360, 180]
    assert load[0]["days_called"] == 2


def test_room_clashes(db: sqlite3.Connection, show: Production) -> None:
    from promptbook.rehearsals import room_clashes, schedule_rehearsal

    _call(db, show.id, "2027-02-01")
    act(
        schedule_rehearsal,
        db,
        show.id,
        rehearsal_on="2027-02-01",
        starts_at="12:00",
        ends_at="14:00",
        called_by="director",
        venue="studio a",
    )
    clashes = room_clashes(db, since="2027-02-01", until="2027-02-28")
    assert len(clashes) == 1
    assert clashes[0]["venue"] == "Studio A"


def test_daily_rehearsal_load(db: sqlite3.Connection, show: Production) -> None:
    from promptbook.rehearsals import daily_rehearsal_load

    _call(db, show.id, "2027-02-01")
    _call(db, show.id, "2027-02-02")
    days = daily_rehearsal_load(db, show.id, since="2027-02-01", until="2027-02-28")
    assert [row["minutes"] for row in days] == [180, 180]
    assert days[0]["first_call"] == "10:00"
    assert days[0]["last_finish"] == "13:00"


def test_longest_rehearsal_streak(db: sqlite3.Connection, show: Production) -> None:
    from promptbook.rehearsals import longest_rehearsal_streak

    for day in ("2027-02-01", "2027-02-02", "2027-02-03", "2027-02-05"):
        _call(db, show.id, day)
    streak = longest_rehearsal_streak(db, show.id)
    assert streak["longest_streak_days"] == 3
    assert streak["streak_ends_on"] == "2027-02-03"
    assert streak["rehearsal_days"] == 4


def test_rehearsal_gaps(db: sqlite3.Connection, show: Production) -> None:
    from promptbook.rehearsals import rehearsal_gaps

    for day in ("2027-02-01", "2027-02-02", "2027-02-06"):
        _call(db, show.id, day)
    gaps = rehearsal_gaps(db, show.id)
    assert gaps == [{"after": "2027-02-02", "before": "2027-02-06", "dark_days": 3}]


def test_duplicate_rehearsal(db: sqlite3.Connection, show: Production) -> None:
    from promptbook.rehearsals import duplicate_rehearsal

    first = _call(db, show.id, "2027-02-01")
    repeated = act(duplicate_rehearsal, db, first, rehearsal_on="2027-02-08")
    assert repeated.rehearsal_on == "2027-02-08"
    assert repeated.starts_at == "10:00"
    assert repeated.venue == "Studio A"


def test_person_weekly_load(db: sqlite3.Connection, show: Production, person: Person) -> None:
    from promptbook.rehearsal_calls import create_call
    from promptbook.rehearsals import person_weekly_load

    rehearsal_id = _call(db, show.id, "2027-02-01")
    act(create_call, db, rehearsal_id, person.id)
    load = person_weekly_load(db, person.id, since="2027-02-01", until="2027-02-28")
    assert load[0]["minutes"] == 180
    assert load[0]["calls"] == 1


def test_absence_followups(db: sqlite3.Connection, show: Production, person: Person) -> None:
    from promptbook.rehearsal_calls import create_call, set_call_status
    from promptbook.rehearsals import absence_followups

    rehearsal_id = _call(db, show.id, "2027-02-01")
    call = act(create_call, db, rehearsal_id, person.id)
    act(set_call_status, db, call.id, status="absent")
    followups = absence_followups(db, show.id)
    assert [row["person_code"] for row in followups] == ["PER-ADA"]


def test_focus_summary(db: sqlite3.Connection) -> None:
    from promptbook.rehearsals import focus_summary, schedule_rehearsal

    othello = make_production(db, code="PROD-OTHELLO", title="Othello")
    act(
        schedule_rehearsal,
        db,
        othello.id,
        rehearsal_on="2027-02-01",
        starts_at="10:00",
        ends_at="12:00",
        called_by="director",
        focus="Fight call",
    )
    summary_rows = focus_summary(db, othello.id)
    assert summary_rows[0]["focus"] == "Fight call"
    assert summary_rows[0]["minutes"] == 120


def test_room_utilisation(db: sqlite3.Connection, show: Production) -> None:
    from promptbook.rehearsals import room_utilisation

    _call(db, show.id, "2027-02-01")
    _call(db, show.id, "2027-02-02")
    rows = room_utilisation(db, since="2027-02-01", until="2027-02-28")
    assert rows == [{"room": "Studio A", "rehearsals": 2, "minutes": 360, "productions": 1}]


def test_person_call_conflicts(db: sqlite3.Connection, show: Production) -> None:
    from conftest import make_person
    from promptbook.rehearsal_calls import create_call
    from promptbook.rehearsals import person_call_conflicts, schedule_rehearsal

    actor = make_person(db)
    first = _call(db, show.id, "2027-02-01")
    second = act(
        schedule_rehearsal,
        db,
        show.id,
        rehearsal_on="2027-02-01",
        starts_at="14:00",
        ends_at="17:00",
        called_by="director",
        venue="Studio B",
    )
    act(create_call, db, first, actor.id)
    act(create_call, db, second.id, actor.id)
    # The call guard prevents this through the API; imported
    # schedules can still land overlapping, which is what
    # the report exists to surface.
    db.execute("UPDATE rehearsals SET starts_at = '11:00' WHERE id = ?", (second.id,))
    rows = person_call_conflicts(db, since="2027-02-01", until="2027-02-28")
    assert len(rows) == 1
    assert rows[0]["person_id"] == actor.id


def test_attendance_rate(db: sqlite3.Connection, show: Production) -> None:
    from conftest import make_person
    from promptbook.rehearsal_calls import create_call, set_call_status
    from promptbook.rehearsals import attendance_rate

    actor = make_person(db)
    rehearsal_id = _call(db, show.id, "2027-02-01")
    call = act(create_call, db, rehearsal_id, actor.id)
    act(set_call_status, db, call.id, status="attended")
    rows = attendance_rate(db, show.id)
    assert rows[0]["person_id"] == actor.id
    assert rows[0]["attendance_bp"] == 10000


def test_rest_day_pattern(db: sqlite3.Connection, show: Production) -> None:
    from promptbook.rehearsal_reports import rest_day_pattern

    _call(db, show.id, "2027-02-01")
    pattern = rest_day_pattern(db, show.id)
    assert pattern["rehearsals"] == 1
    assert pattern["has_rest_day"] is True
    assert sum(pattern["by_weekday"].values()) == 1


def test_called_hours(db: sqlite3.Connection, show: Production) -> None:
    from conftest import make_person
    from promptbook.rehearsal_calls import create_call
    from promptbook.rehearsal_reports import called_hours

    actor = make_person(db)
    rehearsal_id = _call(db, show.id, "2027-02-01")
    act(create_call, db, rehearsal_id, actor.id)
    rows = called_hours(db, show.id)
    assert rows[0]["person_id"] == actor.id
    assert rows[0]["minutes"] == 180
    assert rows[0]["calls"] == 1


def test_rehearsal_cadence(db: sqlite3.Connection, show: Production) -> None:
    from promptbook.rehearsal_reports import rehearsal_cadence

    _call(db, show.id, "2027-02-01")
    _call(db, show.id, "2027-02-08")
    _call(db, show.id, "2027-02-10")
    cadence = rehearsal_cadence(db, show.id)
    assert cadence["gaps_days"] == [7, 2]
    assert cadence["tightening"] is True


def test_call_time_pattern(db: sqlite3.Connection, show: Production) -> None:
    from promptbook.rehearsal_reports import call_time_pattern
    from promptbook.rehearsals import schedule_rehearsal

    _call(db, show.id, "2027-02-01")
    _call(db, show.id, "2027-02-02")
    act(
        schedule_rehearsal,
        db,
        show.id,
        rehearsal_on="2027-02-03",
        starts_at="18:00",
        ends_at="21:00",
        called_by="director",
        venue="Studio A",
    )
    pattern = call_time_pattern(db, show.id)
    assert pattern["modal_start"] == "10:00"
    assert pattern["modal_calls"] == 2
    assert pattern["latest_start"] == "18:00"
    assert pattern["distinct_starts"] == 2
