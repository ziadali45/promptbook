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
