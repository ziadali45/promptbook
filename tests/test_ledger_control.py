"""Ledger control depth: balances, periods, copies."""

from __future__ import annotations

import sqlite3

from conftest import act
from promptbook.accounts import create_account
from promptbook.journals import (
    account_balance_as_of,
    create_entry,
    create_line,
    set_entry_status,
)


def _posted(db: sqlite3.Connection) -> int:
    cash = act(create_account, db, code="1000", name="Cash", kind="asset")
    sales = act(create_account, db, code="4000", name="Sales", kind="income")
    entry = act(create_entry, db, entry_on="2027-01-10", memo="Box office")
    act(create_line, db, entry.id, cash.id, debit_cents="80.00")
    act(create_line, db, entry.id, sales.id, credit_cents="80.00")
    act(set_entry_status, db, entry.id, status="posted")
    return int(cash.id)


def test_account_balance_as_of(db: sqlite3.Connection) -> None:
    cash_id = _posted(db)
    before = account_balance_as_of(db, cash_id, as_of="2027-01-09")
    assert before["balance_cents"] == 0
    after = account_balance_as_of(db, cash_id, as_of="2027-01-31")
    assert after["balance_cents"] == 8000
    assert after["lines"] == 1
