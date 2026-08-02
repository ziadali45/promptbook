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
