"""Headset loans: access equipment and deposits."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance, refuses

from promptbook.headset_loans import (
    headset_loan_summary,
    loan_headset,
    return_headset,
)


def test_headset_loan_summary(db: sqlite3.Connection) -> None:
    _, headset_performance = make_performance(db)
    first = act(
        loan_headset,
        db,
        headset_performance,
        headset_number="HL-01",
        borrower="Ana",
        deposit_cents="10.00",
    )
    second = act(
        loan_headset,
        db,
        headset_performance,
        headset_number="AD-01",
        borrower="Ben",
        kind="audio_description",
        deposit_cents=1000,
    )
    refuses(
        "headset_already_out",
        loan_headset,
        db,
        headset_performance,
        headset_number="HL-01",
    )
    act(return_headset, db, first.id, returned=True)
    act(return_headset, db, second.id, returned=False)
    summary = headset_loan_summary(db, headset_performance)
    assert summary["loans"] == 2
    assert summary["by_kind"]["audio_description"] == 1
    assert summary["unreturned"] == 1
    assert summary["deposits_kept_cents"] == 1000
