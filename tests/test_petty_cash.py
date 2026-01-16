"""Petty cash: recording and receipt coverage."""

from __future__ import annotations

import sqlite3

from tests.conftest import act

from promptbook.petty_cash import petty_cash_summary, record_petty_cash
from promptbook.productions import Production


def test_petty_cash_summary(db: sqlite3.Connection, show: Production) -> None:
    act(
        record_petty_cash,
        db,
        show.id,
        spent_on="2027-02-20",
        amount_cents="12.50",
        category="Props",
        receipt_ref="R-1",
    )
    act(
        record_petty_cash,
        db,
        show.id,
        spent_on="2027-02-21",
        amount_cents=750,
        category="travel",
    )
    summary = petty_cash_summary(db, show.id)
    assert summary["entries"] == 2
    assert summary["total_cents"] == 2000
    assert summary["unreceipted_cents"] == 750
    assert summary["unreceipted_bp"] == 3750
    assert summary["top_category"] == "props"
