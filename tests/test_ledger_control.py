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


def test_copy_entry_as_draft(db: sqlite3.Connection) -> None:
    from promptbook.journals import copy_entry, entry_totals, list_entries

    _posted(db)
    original = list_entries(db).items[0]
    copied = act(copy_entry, db, original.id, entry_on="2027-02-10")
    assert copied.status == "draft"
    assert copied.entry_on == "2027-02-10"
    assert entry_totals(db, copied.id)["balanced"] is True


def test_stale_draft_entries(db: sqlite3.Connection) -> None:
    from promptbook.journals import create_entry, stale_draft_entries

    act(create_entry, db, entry_on="2027-01-01", memo="Forgotten")
    stale = stale_draft_entries(db, as_of="2027-02-01")
    assert len(stale) == 1
    assert stale[0]["age_days"] == 31
    assert stale_draft_entries(db, as_of="2027-01-10") == []


def test_unbalanced_drafts(db: sqlite3.Connection) -> None:
    from promptbook.accounts import create_account
    from promptbook.journals import create_entry, create_line, unbalanced_drafts

    cash = act(create_account, db, code="1000", name="Cash", kind="asset")
    entry = act(create_entry, db, entry_on="2027-01-10", memo="Half done")
    act(create_line, db, entry.id, cash.id, debit_cents="10.00")
    drafts = unbalanced_drafts(db)
    assert len(drafts) == 1
    assert drafts[0]["gap_cents"] == 1000


def test_account_ledger_running_balance(db: sqlite3.Connection) -> None:
    from promptbook.journals import account_ledger

    cash_id = _posted(db)
    ledger = account_ledger(db, cash_id)
    assert len(ledger) == 1
    assert ledger[0]["debit_cents"] == 8000
    assert ledger[0]["balance_cents"] == 8000


def test_largest_entries(db: sqlite3.Connection) -> None:
    from promptbook.journals import largest_entries

    _posted(db)
    entries = largest_entries(db, limit=5)
    assert entries[0]["debit_cents"] == 8000
    assert entries[0]["memo"] == "Box office"


def test_search_entries(db: sqlite3.Connection) -> None:
    from promptbook.journals import search_entries

    _posted(db)
    found_entries = search_entries(db, text="box")
    assert len(found_entries) == 1
    assert found_entries[0]["memo"] == "Box office"
    assert search_entries(db, text="rent") == []


def test_close_and_reopen_period(db: sqlite3.Connection) -> None:
    from promptbook.period_closes import close_period, period_is_closed, reopen_period

    _posted(db)
    closed = act(close_period, db, period="2027-01", closed_on="2027-02-01")
    assert closed.status == "closed"
    assert period_is_closed(db, "2027-01") is True
    reopened = act(reopen_period, db, "2027-01")
    assert reopened.status == "reopened"
    assert period_is_closed(db, "2027-01") is False


def test_posting_into_closed_period_refused(db: sqlite3.Connection) -> None:
    from conftest import raises_code
    from promptbook.journals import copy_entry, list_entries, set_entry_status
    from promptbook.period_closes import close_period

    _posted(db)
    original = list_entries(db).items[0]
    act(close_period, db, period="2027-01", closed_on="2027-02-01")
    late = act(copy_entry, db, original.id, entry_on="2027-01-25")
    with raises_code("period_closed"):
        act(set_entry_status, db, late.id, status="posted")


def test_entries_by_month(db: sqlite3.Connection) -> None:
    from promptbook.ledger_reports import entries_by_month

    _posted(db)
    rows = entries_by_month(db)
    assert rows == [
        {
            "month": "2027-01",
            "posted_entries": 1,
            "draft_entries": 0,
            "posted_cents": 8000,
        }
    ]


def test_reversal_chain(db: sqlite3.Connection) -> None:
    from promptbook.journals import list_entries, reverse_entry
    from promptbook.ledger_reports import reversal_chain

    _posted(db)
    original = list_entries(db).items[0]
    reversal = act(reverse_entry, db, original.id, entry_on="2027-01-15")
    chain = reversal_chain(db, original.id)
    assert [row["entry_id"] for row in chain] == [original.id, reversal.id]
    assert chain[0]["status"] == "reversed"
    assert chain[1]["reversal_of"] == original.id


def test_dormant_accounts(db: sqlite3.Connection) -> None:
    from promptbook.ledger_reports import dormant_accounts

    _posted(db)
    rows = dormant_accounts(db, as_of="2027-12-31", quiet_days=180)
    codes = {row["code"] for row in rows}
    assert codes == {"1000", "4000"}
    assert all(row["quiet_days"] >= 180 for row in rows)
    fresh = dormant_accounts(db, as_of="2027-01-20", quiet_days=180)
    assert fresh == []


def test_account_kind_totals(db: sqlite3.Connection) -> None:
    from promptbook.ledger_reports import account_kind_totals

    _posted(db)
    rows = {row["kind"]: row for row in account_kind_totals(db)}
    assert rows["asset"]["debit_cents"] == 8000
    assert rows["income"]["credit_cents"] == 8000
    assert rows["asset"]["net_cents"] == 8000


def test_period_close_guards(db: sqlite3.Connection) -> None:
    from conftest import refuses
    from promptbook.journals import copy_entry, list_entries
    from promptbook.period_closes import close_period, reopen_period

    _posted(db)
    refuses("period_format", close_period, db, period="2027-1", closed_on="2027-02-01")
    original = list_entries(db).items[0]
    act(copy_entry, db, original.id, entry_on="2027-01-25")
    refuses("period_has_drafts", close_period, db, period="2027-01", closed_on="2027-02-01")
    act(close_period, db, period="2027-02", closed_on="2027-03-01")
    refuses("period_already_closed", close_period, db, period="2027-02", closed_on="2027-03-02")
    refuses("period_not_closed", reopen_period, db, "2027-03")


def test_posting_weekday_pattern(db: sqlite3.Connection) -> None:
    from promptbook.ledger_reports import posting_weekday_pattern

    _posted(db)
    pattern = {row["weekday"]: row for row in posting_weekday_pattern(db)}
    assert sum(row["entries"] for row in pattern.values()) == 1
    assert pattern["Saturday"]["weekend"] is True
    assert pattern["Monday"]["weekend"] is False
