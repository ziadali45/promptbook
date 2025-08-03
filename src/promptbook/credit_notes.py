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


def issue_credit_note(
    conn: Conn,
    invoice_id: int,
    *,
    actor: str,
    amount_cents: int,
    issued_on: str,
    reason: str = "",
    now: Stamp = None,
) -> CreditNote:
    """Credit part of an invoice, never below what was paid.

    The invoice amount shrinks and its status follows
    the new balance; the credit note itself is the
    audit record of why.
    """
    invoice = get_invoice(conn, invoice_id)
    if invoice.status in ("draft", "cancelled", "paid"):
        raise conflict("invoice_not_creditable", "invoice cannot take a credit note")
    if amount_cents <= 0:
        raise conflict("credit_amount_required", "a credit note needs an amount")
    if amount_cents > invoice.outstanding_cents:
        raise conflict("credit_exceeds_outstanding", "credit exceeds the outstanding")
    reduced = invoice.amount_cents - amount_cents
    status = "paid" if reduced == invoice.paid_cents else invoice.status
    if invoice.paid_cents and status == "sent":
        status = "part_paid"
    with mutation(conn, actor, now) as (_actor, stamp):
        update_row(
            conn,
            "invoices",
            invoice_id,
            {"amount_cents": reduced, "status": status, "updated_at": stamp},
        )
        return _NOTES.create(
            conn,
            {
                "invoice_id": invoice_id,
                "amount_cents": amount_cents,
                "reason": reason.strip(),
                "issued_on": parse_date("issued_on", issued_on).isoformat(),
                "status": "issued",
                "notes": "",
            },
            actor,
            now,
        )
