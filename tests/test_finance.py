"""Accounts, journals, invoices, bills, payments."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.accounts import create_account
from promptbook.journals import (
    create_entry,
    create_line,
    entry_totals,
    reverse_entry,
    set_entry_status,
    trial_balance,
)


def test_balanced_journal_and_reversal(db: sqlite3.Connection) -> None:
    cash = act(create_account, db, code="1000", name="Cash", kind="asset")
    sales = act(create_account, db, code="4000", name="Ticket sales", kind="income")
    entry = act(create_entry, db, entry_on="2027-03-01", memo="Box office")
    act(create_line, db, entry.id, cash.id, debit_cents="500.00")
    with raises_code("journal_unbalanced"):
        act(set_entry_status, db, entry.id, status="posted")
    act(create_line, db, entry.id, sales.id, credit_cents="500.00")
    assert entry_totals(db, entry.id)["balanced"] is True
    act(set_entry_status, db, entry.id, status="posted")
    balance = {row["account_code"]: row["balance_cents"] for row in trial_balance(db)}
    assert balance == {"1000": 50000, "4000": -50000}
    reversal = act(reverse_entry, db, entry.id, entry_on="2027-03-02")
    assert reversal.reversal_of == entry.id
    balance = {row["account_code"]: row["balance_cents"] for row in trial_balance(db)}
    assert balance == {"1000": 0, "4000": 0}
