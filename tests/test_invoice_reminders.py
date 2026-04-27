"""Invoice reminders: snapshots, duplicates, bounce rate."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, refuses

from promptbook.invoice_reminders import (
    acknowledge_reminder,
    reminder_summary,
    send_invoice_reminder,
)
from promptbook.invoices import create_invoice, record_payment


def test_reminder_summary(db: sqlite3.Connection) -> None:
    hire_invoice = act(
        create_invoice,
        db,
        code="INV-HIRE",
        customer="School",
        issued_on="2027-03-01",
        due_on="2027-03-31",
        amount_cents="800.00",
    )
    first = act(
        send_invoice_reminder,
        db,
        hire_invoice.id,
        sent_on="2027-04-02",
        channel="email",
    )
    assert first.amount_due_cents == 80000
    refuses(
        "reminder_duplicate",
