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
