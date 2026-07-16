"""Discrepancies: reporting, explaining, open variance."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance, refuses

from promptbook.discrepancies import (
    discrepancy_summary,
    explain_discrepancy,
    report_discrepancy,
)


def test_discrepancy_summary(db: sqlite3.Connection) -> None:
    _, till_performance = make_performance(db)
    refuses(
        "discrepancy_none",
        report_discrepancy,
        db,
        till_performance,
        reported_on="2027-03-02",
        expected_cents=50000,
        counted_cents=50000,
    )
    short = act(
        report_discrepancy,
        db,
        till_performance,
        reported_on="2027-03-02",
        expected_cents=50000,
        counted_cents=48500,
    )
    summary = discrepancy_summary(db)
    assert summary["open"] == 1
    assert summary["open_variance_cents"] == -1500
    assert summary["explained_bp"] == 0
    explained = act(explain_discrepancy, db, short.id, actor="producer")
    assert explained.explained_by == "producer"
    refuses("discrepancy_closed", explain_discrepancy, db, short.id)
    after = discrepancy_summary(db)
    assert after["explained"] == 1
    assert after["explained_bp"] == 10000
