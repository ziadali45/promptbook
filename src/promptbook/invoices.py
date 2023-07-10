"""Invoices owed to the company and bills it owes."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict, validation
from promptbook.family import Family, Page, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, mutation, query_dicts, update_row
from promptbook.timeutil import parse_date, parse_window
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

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


def create_invoice(
    conn: Conn,
    *,
    actor: str,
    issued_on: str,
    due_on: str,
    production_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> Invoice:
    if production_id is not None:
        get_production(conn, production_id)
    issued, due = parse_window(issued_on, due_on)
    cleaned = clean_fields(values, _INVOICE_SPECS, partial=False)
    require_present(cleaned, "invoice", "code", "customer")
    if not cleaned.get("amount_cents"):
        raise conflict("invoice_amount_required", "an invoice needs an amount")
    row = {
        **cleaned,
        "production_id": production_id,
        "issued_on": issued.isoformat(),
        "due_on": due.isoformat(),
        "paid_cents": 0,
        "status": "draft",
    }
    return _INVOICES.create(conn, row, actor, now, unique_field="code")


def list_invoices(
    conn: Conn,
    *,
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> Page[Invoice]:
    if status is not None and status not in INVOICE_STATUSES:
        raise validation("status_invalid", f"status must be one of {INVOICE_STATUSES}")
    return _INVOICES.page(conn, "due_on", limit, offset, equals={"status": status})


BILL_STATUSES = ("received", "approved", "part_paid", "paid", "disputed", "cancelled")
BILL_TRANSITIONS = {
    "received": ("approved", "disputed", "cancelled"),
    "approved": ("part_paid", "paid", "disputed", "cancelled"),
    "part_paid": ("paid", "disputed"),
    "disputed": ("approved", "cancelled"),
    "paid": (),
    "cancelled": ("received",),
}


@dataclass(frozen=True)
class Bill(TimestampedRecord):
    supplier: str
    production_id: int | None
    category: str
    received_on: str
    due_on: str
    amount_cents: int
    paid_cents: int
    status: str
    notes: str

    @property
    def outstanding_cents(self) -> int:
        return self.amount_cents - self.paid_cents


_BILLS = Family("bills", Bill, "bill")
_BILL_SPECS: dict[str, FieldSpec] = {
    "supplier": ("text", 160),
    "category": ("optional_text", 80),
    "amount_cents": _MONEY,
    "notes": ("optional_text", 500),
}

get_bill = _BILLS.get
update_bill = _BILLS.updater(_BILL_SPECS)
set_bill_status = status_setter("bills", "bill", get_bill, BILL_STATUSES, BILL_TRANSITIONS)


def create_bill(
    conn: Conn,
    *,
    actor: str,
    received_on: str,
    due_on: str,
    production_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> Bill:
    if production_id is not None:
        get_production(conn, production_id)
    received, due = parse_window(received_on, due_on)
    cleaned = clean_fields(values, _BILL_SPECS, partial=False)
    require_present(cleaned, "bill", "supplier")
    if not cleaned.get("amount_cents"):
        raise conflict("bill_amount_required", "a bill needs an amount")
    cleaned["category"] = cleaned.get("category") or "other"
    row = {
        **cleaned,
        "production_id": production_id,
        "received_on": received.isoformat(),
        "due_on": due.isoformat(),
        "paid_cents": 0,
        "status": "received",
    }
    return _BILLS.create(conn, row, actor, now)


def list_bills(
    conn: Conn,
    *,
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> Page[Bill]:
    if status is not None and status not in BILL_STATUSES:
        raise validation("status_invalid", f"status must be one of {BILL_STATUSES}")
    return _BILLS.page(conn, "due_on", limit, offset, equals={"status": status})


PAYMENT_METHODS = ("bank_transfer", "card", "cash", "cheque", "other")


@dataclass(frozen=True)
class Payment(TimestampedRecord):
    kind: str
    invoice_id: int | None
    bill_id: int | None
    paid_on: str
    amount_cents: int
    method: str
    reference: str
    notes: str


_PAYMENTS = Family("payments", Payment, "payment")
_PAYMENT_SPECS: dict[str, FieldSpec] = {
    "amount_cents": _MONEY,
    "method": ("choice", PAYMENT_METHODS),
    "reference": ("optional_text", 120),
    "notes": ("optional_text", 500),
}

get_payment = _PAYMENTS.get


def record_payment(
    conn: Conn,
    *,
    actor: str,
    paid_on: str,
    invoice_id: int | None = None,
    bill_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> Payment:
    """Record a payment and move the parent balance atomically.

    Exactly one parent is required. Overpayment is refused
    rather than clamped, and the parent status follows the
    balance: part_paid until the outstanding reaches zero.
    """
    if (invoice_id is None) == (bill_id is None):
        raise conflict("payment_parent_required", "name exactly one parent")
    cleaned = clean_fields(values, _PAYMENT_SPECS, partial=False)
    amount = cleaned.get("amount_cents") or 0
    if amount <= 0:
        raise conflict("payment_amount_required", "a payment needs an amount")
    cleaned["method"] = cleaned.get("method") or "bank_transfer"
    with mutation(conn, actor, now) as (_actor, stamp):
        if invoice_id is not None:
            parent: Any = get_invoice(conn, invoice_id)
            table, kind = "invoices", "invoice"
            if parent.status not in ("sent", "part_paid"):
                raise conflict("invoice_not_payable", "invoice is not payable")
        else:
            parent = get_bill(conn, int(bill_id or 0))
            table, kind = "bills", "bill"
            if parent.status not in ("approved", "part_paid"):
                raise conflict("bill_not_payable", "bill is not payable")
        if amount > parent.outstanding_cents:
            raise conflict("payment_overpays", "payment exceeds the outstanding")
        paid = parent.paid_cents + amount
        status = "paid" if paid == parent.amount_cents else "part_paid"
        update_row(
            conn,
            table,
            parent.id,
            {"paid_cents": paid, "status": status, "updated_at": stamp},
        )
        return _PAYMENTS.create(
            conn,
            {
                **cleaned,
                "kind": kind,
                "invoice_id": invoice_id,
                "bill_id": bill_id,
                "paid_on": parse_date("paid_on", paid_on).isoformat(),
            },
            actor,
            now,
        )


def aged_debtors(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Outstanding invoices bucketed by days overdue."""
    day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT code, customer, due_on,
               amount_cents - paid_cents AS outstanding_cents,
               CAST(julianday(?) - julianday(due_on) AS INTEGER)
                   AS days_overdue
        FROM invoices
        WHERE status IN ('sent', 'part_paid')
        ORDER BY due_on, code
        """,
        (day,),
    )


def aged_creditors(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Outstanding bills bucketed by days overdue."""
    day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT supplier, category, due_on,
               amount_cents - paid_cents AS outstanding_cents,
               CAST(julianday(?) - julianday(due_on) AS INTEGER)
                   AS days_overdue
        FROM bills
        WHERE status IN ('received', 'approved', 'part_paid')
        ORDER BY due_on, supplier
        """,
        (day,),
    )
