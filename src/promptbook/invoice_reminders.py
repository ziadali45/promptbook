"""Invoice reminders: chasing what productions are owed.

Each reminder snapshots the amount due when it was sent,
so a later part-payment never rewrites what the customer
was actually asked for; paid invoices refuse reminders.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.invoices import get_invoice
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date

REMINDER_CHANNELS = ("email", "letter", "phone", "in_person")
REMINDER_STATUSES = ("sent", "acknowledged", "bounced")


@dataclass(frozen=True)
class InvoiceReminder(TimestampedRecord):
    invoice_id: int
    sent_on: str
    channel: str
    amount_due_cents: int
    status: str
    notes: str


_REMINDERS = Family("invoice_reminders", InvoiceReminder, "invoice_reminder")
get_invoice_reminder = _REMINDERS.get
list_invoice_reminders = _REMINDERS.child_lister(
    get_invoice, "invoice_id", "sent_on", status_choices=REMINDER_STATUSES
)


def send_invoice_reminder(
    conn: Conn,
    invoice_id: int,
    *,
    actor: str,
    sent_on: str,
    channel: str = "email",
    now: Stamp = None,
) -> InvoiceReminder:
    """Send a reminder for the invoice's outstanding balance."""
    invoice = get_invoice(conn, invoice_id)
    if channel not in REMINDER_CHANNELS:
        raise validation("reminder_channel", "unknown reminder channel")
    if invoice.outstanding_cents <= 0:
        raise conflict("reminder_settled", "invoice has nothing outstanding")
    same_day = query_dicts(
        conn,
        "SELECT id FROM invoice_reminders WHERE invoice_id = ?"
        " AND sent_on = ? AND channel = ?",
        (invoice.id, parse_date("sent_on", sent_on).isoformat(), channel),
    )
    if same_day:
        raise conflict("reminder_duplicate", "already reminded that day")
    return _REMINDERS.create(
        conn,
        {
            "invoice_id": invoice.id,
            "sent_on": parse_date("sent_on", sent_on).isoformat(),
            "channel": channel,
            "amount_due_cents": invoice.outstanding_cents,
            "status": "sent",
        },
        actor,
        now,
    )


def acknowledge_reminder(
    conn: Conn,
    reminder_id: int,
    *,
    actor: str,
    bounced: bool = False,
    now: Stamp = None,
) -> InvoiceReminder:
    """Record the customer's response to a reminder."""
    reminder = get_invoice_reminder(conn, reminder_id)
    if reminder.status != "sent":
        raise conflict("reminder_answered", "reminder already has an outcome")
    return _REMINDERS.update(
        conn,
        reminder_id,
        {"status": "bounced" if bounced else "acknowledged"},
        actor,
        now,
    )


def reminder_summary(conn: Conn) -> dict[str, Any]:
    """Reminder volume and bounce rate across all invoices."""
    reminder_rows = query_dicts(
        conn,
        "SELECT channel, status, amount_due_cents FROM invoice_reminders",
        (),
    )
    bounced = sum(1 for row in reminder_rows if row["status"] == "bounced")
    by_channel = {
        channel: sum(1 for row in reminder_rows if row["channel"] == channel)
        for channel in REMINDER_CHANNELS
    }
    return {
        "reminders": len(reminder_rows),
        "by_channel": by_channel,
        "bounced": bounced,
        "bounce_bp": share_bp(bounced, len(reminder_rows)),
        "chased_cents": sum(int(row["amount_due_cents"]) for row in reminder_rows),
    }
