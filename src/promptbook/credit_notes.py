"""Credit notes: reducing an invoice without rewriting it."""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.invoices import get_invoice
from promptbook.store import Conn, Stamp, mutation, update_row
from promptbook.timeutil import parse_date


@dataclass(frozen=True)
class CreditNote(TimestampedRecord):
    invoice_id: int
    amount_cents: int
    reason: str
    issued_on: str
    status: str
    notes: str


_NOTES = Family("credit_notes", CreditNote, "credit_note")
get_credit_note = _NOTES.get
list_credit_notes = _NOTES.child_lister(get_invoice, "invoice_id", "issued_on")
