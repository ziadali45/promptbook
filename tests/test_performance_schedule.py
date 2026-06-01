"""Performance scheduling depth: sheets, moves, series."""

from __future__ import annotations

import sqlite3

from conftest import make_performance
from promptbook.performances import get_performance, venue_day_sheet


def test_venue_day_sheet(db: sqlite3.Connection) -> None:
    _schedule_production, schedule_performance = make_performance(db)
    venue_id = get_performance(db, schedule_performance).venue_id
    sheet = venue_day_sheet(db, venue_id, on="2027-03-01")
    assert len(sheet) == 1
    assert sheet[0]["production_code"] == "PROD-HAMLET"
    assert sheet[0]["starts_at"] == "19:30"
    assert venue_day_sheet(db, venue_id, on="2027-03-02") == []


def test_reschedule_performance(db: sqlite3.Connection) -> None:
    from conftest import act, raises_code
    from promptbook.performances import reschedule_performance

    _schedule_production, schedule_performance = make_performance(db)
    moved = act(
        reschedule_performance,
        db,
        schedule_performance,
        performance_on="2027-03-02",
        starts_at="20:00",
        doors_at="19:30",
    )
    assert moved.performance_on == "2027-03-02"
    assert moved.starts_at == "20:00"
    with raises_code("doors_after_curtain"):
        act(
            reschedule_performance,
            db,
            schedule_performance,
            performance_on="2027-03-03",
            starts_at="19:00",
            doors_at="19:30",
        )


def test_clone_performance(db: sqlite3.Connection) -> None:
    from conftest import act
    from promptbook.performances import clone_performance

    _schedule_production, schedule_performance = make_performance(db)
    added = act(clone_performance, db, schedule_performance, performance_on="2027-03-02")
    assert added.performance_on == "2027-03-02"
    assert added.starts_at == "19:30"
    assert added.capacity == 10
    assert added.status == "scheduled"


def test_change_capacity(db: sqlite3.Connection) -> None:
    from conftest import act
    from promptbook.performances import change_capacity

    _schedule_production, schedule_performance = make_performance(db)
    resized = act(change_capacity, db, schedule_performance, capacity=12)
    assert resized.capacity == 12


def test_venue_turnarounds(db: sqlite3.Connection) -> None:
    from conftest import act
    from promptbook.performances import get_performance, schedule_performance, venue_turnarounds

    schedule_production, schedule_performance = make_performance(db)
    venue_id = get_performance(db, schedule_performance).venue_id
    act(
        schedule_performance,
        db,
        schedule_production,
        venue_id,
        performance_on="2027-03-01",
        starts_at="14:00",
        doors_at="13:30",
    )
    gaps = venue_turnarounds(db, venue_id, on="2027-03-01")
    assert len(gaps) == 1
    assert gaps[0]["gap_minutes"] == 160
    assert gaps[0]["tight"] is False


def test_double_performance_days(db: sqlite3.Connection) -> None:
    from conftest import act
    from promptbook.performances import (
        double_performance_days,
        get_performance,
        schedule_performance,
    )

    schedule_production, schedule_performance = make_performance(db)
    venue_id = get_performance(db, schedule_performance).venue_id
    act(
        schedule_performance,
        db,
        schedule_production,
        venue_id,
        performance_on="2027-03-01",
        starts_at="14:00",
    )
    days = double_performance_days(db, schedule_production)
    assert len(days) == 1
    assert days[0]["performances"] == 2


def test_dark_days(db: sqlite3.Connection) -> None:
    from conftest import act
    from promptbook.performances import clone_performance, dark_days

    schedule_production, schedule_performance = make_performance(db)
    act(clone_performance, db, schedule_performance, performance_on="2027-03-05")
    assert dark_days(db, schedule_production) == [
        {"after": "2027-03-01", "before": "2027-03-05", "dark_days": 3}
    ]


def test_run_bookends(db: sqlite3.Connection) -> None:
    from conftest import act
    from promptbook.performances import clone_performance, run_bookends

    hamlet_id, opening_id = make_performance(db)
    act(clone_performance, db, opening_id, performance_on="2027-03-20")
    bookends = run_bookends(db, hamlet_id)
    assert bookends["performances"] == 2
    assert bookends["first"]["performance_on"] == "2027-03-01"
    assert bookends["last"]["performance_on"] == "2027-03-20"


def test_occupancy_by_performance(db: sqlite3.Connection) -> None:
    from promptbook.performance_reports import occupancy_by_performance

    schedule_production, _schedule_performance = make_performance(db)
    rows = occupancy_by_performance(db, schedule_production)
    assert len(rows) == 1
    assert rows[0]["sold"] == 0
    assert rows[0]["occupancy_bp"] == 0
    assert rows[0]["capacity"] > 0


def test_sellout_performances_empty(db: sqlite3.Connection) -> None:
    from promptbook.performance_reports import sellout_performances

    schedule_production, _schedule_performance = make_performance(db)
    assert sellout_performances(db, schedule_production) == []


def test_curtain_pattern(db: sqlite3.Connection) -> None:
    from promptbook.performance_reports import curtain_pattern

    schedule_production, _schedule_performance = make_performance(db)
    pattern = curtain_pattern(db, schedule_production)
    assert pattern["performances"] == 1
    assert pattern["evenings"] == 1
    assert pattern["matinees"] == 0


def test_weekday_sales(db: sqlite3.Connection) -> None:
    from promptbook.performance_reports import weekday_sales

    schedule_production, _schedule_performance = make_performance(db)
    rows = weekday_sales(db, schedule_production)
    assert len(rows) == 1
    assert rows[0]["performances"] == 1
    assert rows[0]["sold"] == 0


def test_performance_guards(db: sqlite3.Connection) -> None:
    from conftest import act, refuses
    from promptbook.performances import (
        change_capacity,
        reschedule_performance,
        set_performance_status,
    )

    _schedule_production, schedule_performance = make_performance(db)
    refuses("capacity_negative", change_capacity, db, schedule_performance, capacity=-1)
    act(set_performance_status, db, schedule_performance, status="cancelled")
    refuses(
        "performance_finished",
        reschedule_performance,
        db,
        schedule_performance,
        performance_on="2027-03-05",
        starts_at="19:30",
    )
    refuses("performance_finished", change_capacity, db, schedule_performance, capacity=5)


def test_matinee_evening_split(db: sqlite3.Connection) -> None:
    from conftest import act
    from promptbook.performance_reports import matinee_evening_split
    from promptbook.performances import get_performance, schedule_performance

    schedule_production, schedule_performance = make_performance(db)
    venue_id = get_performance(db, schedule_performance).venue_id
    act(
        schedule_performance,
        db,
        schedule_production,
        venue_id,
        performance_on="2027-03-02",
        starts_at="14:00",
        capacity=10,
    )
    split = matinee_evening_split(db, schedule_production)
    assert split["performances"] == 2
    assert split["matinees"] == 1
    assert split["evenings"] == 1
    assert split["matinee_share_bp"] == 5000
