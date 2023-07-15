"""Accounts, journals, invoices, bills, payments."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.accounts import create_account
from promptbook.invoices import (
    aged_debtors,
    create_bill,
    create_invoice,
    get_invoice,
    record_payment,
    set_bill_status,
    set_invoice_status,
)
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


def test_invoice_and_bill_payments(db: sqlite3.Connection) -> None:
    invoice = act(
        create_invoice,
        db,
        code="INV-1",
        customer="School",
        issued_on="2027-03-01",
        due_on="2027-03-31",
        amount_cents="1000.00",
    )
    act(set_invoice_status, db, invoice.id, status="sent")
    with raises_code("payment_overpays"):
        act(record_payment, db, paid_on="2027-03-10", invoice_id=invoice.id, amount_cents="1000.01")
    act(record_payment, db, paid_on="2027-03-10", invoice_id=invoice.id, amount_cents="400.00")
    part = get_invoice(db, invoice.id)
    assert part.status == "part_paid"
    assert part.outstanding_cents == 60000
    debtors = aged_debtors(db, as_of="2027-04-15")
    assert debtors[0]["days_overdue"] == 15
    act(record_payment, db, paid_on="2027-04-16", invoice_id=invoice.id, amount_cents="600.00")
    assert get_invoice(db, invoice.id).status == "paid"
    bill = act(
        create_bill,
        db,
        supplier="Lumber yard",
        received_on="2027-03-05",
        due_on="2027-04-04",
        amount_cents="250.00",
        category="set",
    )
    act(set_bill_status, db, bill.id, status="approved")
    payment = act(record_payment, db, paid_on="2027-03-20", bill_id=bill.id, amount_cents="250.00")
    assert payment.kind == "bill"
