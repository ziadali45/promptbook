"""Bank deposits: cash banked against counted takings."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance

from promptbook.bank_deposits import record_bank_deposit, unbanked_cash
from promptbook.box_floats import count_box_float


def test_unbanked_cash(db: sqlite3.Connection) -> None:
    deposit_production, deposit_performance = make_performance(db)
    act(
        count_box_float,
        db,
        deposit_performance,
        opening_float_cents=5000,
        cash_takings_cents=12000,
        counted_cents=17000,
        counted_on="2027-03-01",
    )
    deposit = act(
        record_bank_deposit,
        db,
        deposit_performance,
        amount_cents="90.00",
        deposited_on="2027-03-02",
        reference="DEP-1",
    )
    assert deposit.amount_cents == 9000
    summary = unbanked_cash(db, deposit_production)
    assert summary["unbanked_cents"] == 3000
    assert summary["banked_bp"] == 7500
    assert summary["deposits"] == 1
