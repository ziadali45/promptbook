"""Crew calls: department calls and arrival counts."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance, refuses

from promptbook.crew_calls import call_crew, crew_call_summary, record_crew_arrivals


def test_crew_call_summary(db: sqlite3.Connection) -> None:
    _, crew_performance = make_performance(db)
    stage = act(
        call_crew,
        db,
        crew_performance,
        department="stage",
        call_at="18:00",
        headcount=6,
    )
    lighting = act(
        call_crew,
        db,
        crew_performance,
        department="lighting",
        call_at="18:15",
        headcount=3,
    )
    refuses(
        "crew_called",
        call_crew,
        db,
        crew_performance,
        department="stage",
        call_at="18:30",
        headcount=2,
    )
    refuses(
        "crew_department",
        call_crew,
        db,
        crew_performance,
        department="catering",
        call_at="18:30",
        headcount=2,
    )
    refuses("crew_arrivals", record_crew_arrivals, db, stage.id, arrived_count=7)
    act(record_crew_arrivals, db, stage.id, arrived_count=6)
    act(record_crew_arrivals, db, lighting.id, arrived_count=2)
    refuses("crew_counted", record_crew_arrivals, db, stage.id, arrived_count=6)
    summary = crew_call_summary(db, crew_performance)
    assert summary["called"] == 9
    assert summary["arrived"] == 8
    assert summary["short_departments"] == ["lighting"]
    assert summary["arrived_bp"] == 8888
