"""Rigging systems and inspections."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.rigging import (
    RiggingSystem,
    complete_inspection,
    get_system,
    install_system,
    list_inspections,
    schedule_inspection,
    set_inspection_status,
)


def _fly_bar(conn: sqlite3.Connection) -> RiggingSystem:
    return act(
        install_system,
        conn,
        code="RIG-FLY-1",
        name="Fly bar one",
        load_capacity_kg=500,
        installed_on="2026-06-01",
        last_inspection_on="2026-12-01",
        next_inspection_on="2027-06-01",
    )


def test_inspection_completion_moves_dates(db: sqlite3.Connection) -> None:
    fly_bar = _fly_bar(db)
    assert fly_bar.status == "in_service"
    assert not fly_bar.inspection_due
    annual = act(
        schedule_inspection,
        db,
        fly_bar.id,
        inspector="Rita Rigger",
        inspected_on="2027-05-20",
        load_tested_kg=450,
        result="passed",
        next_due_on="2027-11-20",
    )
    with raises_code("inspection_complete_via_complete"):
        act(set_inspection_status, db, annual.id, status="completed")
    completed = act(complete_inspection, db, annual.id)
    assert completed.passed
    refreshed = get_system(db, fly_bar.id)
    assert refreshed.last_inspection_on == "2027-05-20"
    assert refreshed.next_inspection_on == "2027-11-20"
    assert list_inspections(db, fly_bar.id, status="completed").total == 1
