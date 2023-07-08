"""Refusal branches in finance families."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.accounts import create_account, kind_summary
from promptbook.invoices import (
    aged_creditors,
    create_bill,
    create_invoice,
    list_bills,
    list_invoices,
    record_payment,
)
from promptbook.journals import create_entry, create_line, list_entries, reverse_entry


def test_finance_refusals(db: sqlite3.Connection) -> None:
    cash = act(create_account, db, code="1000", name="Cash", kind="asset")
    assert kind_summary(db)[0]["accounts"] == 1
    entry = act(create_entry, db, entry_on="2027-03-01")
    with raises_code("journal_line_one_sided"):
        act(create_line, db, entry.id, cash.id)
    with raises_code("journal_line_one_sided"):
        act(create_line, db, entry.id, cash.id, debit_cents=100, credit_cents=100)
    with raises_code("journal_not_posted"):
        act(reverse_entry, db, entry.id, entry_on="2027-03-02")
    assert list_entries(db, status="draft").total == 1
    with raises_code("status_invalid"):
        list_entries(db, status="bogus")
    with raises_code("invoice_amount_required"):
        act(
            create_invoice,
            db,
            code="INV-0",
            customer="School",
            issued_on="2027-03-01",
            due_on="2027-03-31",
        )
    with raises_code("bill_amount_required"):
        act(create_bill, db, supplier="Yard", received_on="2027-03-01", due_on="2027-03-31")
    with raises_code("payment_parent_required"):
        act(record_payment, db, paid_on="2027-03-10", amount_cents=100)
    assert list_invoices(db).total == 0
    assert list_bills(db).total == 0
    assert aged_creditors(db, as_of="2027-04-01") == []
