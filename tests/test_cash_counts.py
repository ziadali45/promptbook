"""Cash counts: variance flagging and verification."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, refuses

from promptbook.cash_counts import (
    cash_count_summary,
    record_cash_count,
    verify_cash_count,
)


def test_cash_count_summary(db: sqlite3.Connection) -> None:
    monday = act(
        record_cash_count,
        db,
        counted_on="2027-03-08",
        counted_by="priya",
        expected_cents=120000,
        counted_cents=119500,
    )
    assert monday.status == "flagged"
    refuses("count_self", verify_cash_count, db, monday.id, actor="priya")
    act(verify_cash_count, db, monday.id, actor="producer")
    refuses("count_verified", verify_cash_count, db, monday.id, actor="producer")
    act(
        record_cash_count,
        db,
        counted_on="2027-03-09",
        counted_by="priya",
        expected_cents=80000,
        counted_cents=80000,
    )
    summary = cash_count_summary(db)
    assert summary["counts"] == 2
    assert summary["flagged"] == 0
    assert summary["verified"] == 1
    assert summary["variance_cents"] == -500
    assert summary["verified_bp"] == 5000
