"""Bank reconciliation."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, raises_code
from promptbook.bank import (
    create_bank_account,
    list_bank_accounts,
    set_bank_account_active,
)


def test_bank_account_register(db: sqlite3.Connection) -> None:
    account = act(
        create_bank_account,
        db,
        code="BANK-MAIN",
        name="Main account",
        bank_name="Example Bank",
        opening_cents="1000.00",
    )
    assert account.kind == "current"
    assert account.opening_cents == 100000
    assert list_bank_accounts(db, kind="current").total == 1
    assert list_bank_accounts(db, kind="savings").total == 0
    with raises_code("bank_account_exists"):
        act(create_bank_account, db, code="BANK-MAIN", name="Duplicate")
    act(set_bank_account_active, db, account.id, active=False)
    assert list_bank_accounts(db, active=True).total == 0
