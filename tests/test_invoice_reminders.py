"""Invoice reminders: snapshots, duplicates, bounce rate."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, refuses

from promptbook.invoice_reminders import (
    acknowledge_reminder,
    reminder_summary,
    send_invoice_reminder,
)
from promptbook.invoices import create_invoice, record_payment, set_invoice_status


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
        send_invoice_reminder,
        db,
        hire_invoice.id,
        sent_on="2027-04-02",
        channel="email",
    )
    refuses(
        "reminder_channel",
        send_invoice_reminder,
        db,
        hire_invoice.id,
        sent_on="2027-04-03",
        channel="pigeon",
    )
    act(acknowledge_reminder, db, first.id, bounced=True)
    refuses("reminder_answered", acknowledge_reminder, db, first.id)
    act(set_invoice_status, db, hire_invoice.id, status="sent")
    act(
        record_payment,
        db,
        paid_on="2027-04-10",
        invoice_id=hire_invoice.id,
        amount_cents="800.00",
    )
    refuses(
        "reminder_settled",
        send_invoice_reminder,
        db,
        hire_invoice.id,
        sent_on="2027-04-11",
    )
    summary = reminder_summary(db)
    assert summary["reminders"] == 1
    assert summary["bounced"] == 1
    assert summary["bounce_bp"] == 10000
    assert summary["chased_cents"] == 80000
