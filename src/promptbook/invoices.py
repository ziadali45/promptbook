"""Invoices owed to the company and bills it owes."""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec

INVOICE_STATUSES = ("draft", "sent", "part_paid", "paid", "cancelled")
INVOICE_TRANSITIONS = {
    "draft": ("sent", "cancelled"),
    "sent": ("part_paid", "paid", "cancelled"),
    "part_paid": ("paid", "cancelled"),
    "paid": (),
    "cancelled": ("draft",),
}
_MONEY = ("money_cents", (0, 2_000_000_000, False))


@dataclass(frozen=True)
class Invoice(TimestampedRecord):
    code: str
    customer: str
    production_id: int | None
    issued_on: str
    due_on: str
    amount_cents: int
    paid_cents: int
    status: str
    notes: str

    @property
    def outstanding_cents(self) -> int:
        return self.amount_cents - self.paid_cents


_INVOICES = Family("invoices", Invoice, "invoice")
_INVOICE_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "customer": ("text", 160),
    "amount_cents": _MONEY,
    "notes": ("optional_text", 500),
}

get_invoice = _INVOICES.get
update_invoice = _INVOICES.updater(_INVOICE_SPECS, unique_field="code")
set_invoice_status = status_setter(
    "invoices", "invoice", get_invoice, INVOICE_STATUSES, INVOICE_TRANSITIONS
)
