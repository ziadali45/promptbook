"""First aid: incident logging and severity summary."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance, refuses

from promptbook.first_aid import close_first_aid, first_aid_summary, report_first_aid


def test_first_aid_summary(db: sqlite3.Connection) -> None:
    _, aid_performance = make_performance(db)
    first = act(
        report_first_aid,
        db,
        aid_performance,
        reported_at="19:40",
        location="stalls",
        severity="minor",
    )
    act(
        report_first_aid,
        db,
        aid_performance,
        reported_at="20:15",
        location="foyer",
        severity="serious",
        treated_by="medic",
        ambulance_called=True,
    )
    refuses(
        "first_aid_treater",
        report_first_aid,
        db,
        aid_performance,
        reported_at="20:30",
        severity="serious",
        treated_by="",
    )
    act(close_first_aid, db, first.id)
    summary = first_aid_summary(db, aid_performance)
    assert summary["incidents"] == 2
    assert summary["by_severity"]["serious"] == 1
    assert summary["ambulance_calls"] == 1
    assert summary["open_cases"] == 1
