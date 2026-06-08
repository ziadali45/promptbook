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
