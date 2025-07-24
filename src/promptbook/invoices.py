"""Invoices owed to the company and bills it owes."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.receivables_reports import aged_creditors, aged_debtors
from promptbook.store import Conn, Stamp, mutation, query_dicts, update_row
from promptbook.timeutil import parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields

__all__ = ["aged_creditors", "aged_debtors"]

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


def _invoice_amount(row: dict[str, Any]) -> None:
    if not row.get("amount_cents"):
        raise conflict("invoice_amount_required", "an invoice needs an amount")


create_invoice = _INVOICES.creator(
    _INVOICE_SPECS,
    "code",
    "customer",
    defaults={"amount_cents": 0, "paid_cents": 0, "status": "draft"},
    active=False,
    dates=("issued_on", "due_on"),
    required_dates=("issued_on", "due_on"),
    refs=(("production_id", get_production),),
    window=("issued_on", "due_on", "window_inverted", "until must not precede since"),
    row_guard=_invoice_amount,
    unique_field="code",
)


list_invoices = _INVOICES.lister("due_on", {"status": INVOICE_STATUSES}, active=False)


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


def _bill_amount(row: dict[str, Any]) -> None:
    if not row.get("amount_cents"):
        raise conflict("bill_amount_required", "a bill needs an amount")


create_bill = _BILLS.creator(
    _BILL_SPECS,
    "supplier",
    defaults={
        "category": "other",
        "amount_cents": 0,
        "paid_cents": 0,
        "status": "received",
    },
    active=False,
    dates=("received_on", "due_on"),
    required_dates=("received_on", "due_on"),
    refs=(("production_id", get_production),),
    window=("received_on", "due_on", "window_inverted", "until must not precede since"),
    row_guard=_bill_amount,
)


list_bills = _BILLS.lister("due_on", {"status": BILL_STATUSES}, active=False)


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


def customer_statement(conn: Conn, *, customer: str) -> dict[str, Any]:
    """One customer's invoices with the balance still owed.

    Cancelled invoices are listed for the audit trail but
    excluded from the outstanding total, matching how a
    statement sent to the customer would read.
    """
    name = customer.strip()
    if not name:
        raise conflict("customer_required", "a customer name is required")
    rows = query_dicts(
        conn,
        """
        SELECT id AS invoice_id, code, issued_on, due_on,
               amount_cents, paid_cents,
               amount_cents - paid_cents AS outstanding_cents,
               status
        FROM invoices
        WHERE lower(customer) = lower(?)
        ORDER BY issued_on, code
        """,
        (name,),
    )
    owed = sum(int(row["outstanding_cents"]) for row in rows if row["status"] != "cancelled")
    return {"customer": name, "invoices": rows, "outstanding_cents": owed}


def supplier_statement(conn: Conn, *, supplier: str) -> dict[str, Any]:
    """One supplier's bills with the balance still payable.

    Disputed bills are listed and counted separately: the
    company still owes an answer on them, but they are
    not part of the amount ready to pay.
    """
    name = supplier.strip()
    if not name:
        raise conflict("supplier_required", "a supplier name is required")
    rows = query_dicts(
        conn,
        """
        SELECT id AS bill_id, category, received_on, due_on,
               amount_cents, paid_cents,
               amount_cents - paid_cents AS outstanding_cents,
               status
        FROM bills
        WHERE lower(supplier) = lower(?)
        ORDER BY received_on, id
        """,
        (name,),
    )
    payable = sum(
        int(row["outstanding_cents"])
        for row in rows
        if row["status"] in ("received", "approved", "part_paid")
    )
    disputed = sum(int(row["outstanding_cents"]) for row in rows if row["status"] == "disputed")
    return {
        "supplier": name,
        "bills": rows,
        "payable_cents": payable,
        "disputed_cents": disputed,
    }


def overdue_escalation(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Overdue invoices with the chase step each has reached.

    Steps are reminder at a week, second notice at a
    month, and final demand after sixty days, so the
    finance inbox sorts itself by urgency.
    """
    day = parse_date("as_of", as_of).isoformat()
    rows = query_dicts(
        conn,
        """
        SELECT code, customer, due_on,
               amount_cents - paid_cents AS outstanding_cents,
               CAST(julianday(?) - julianday(due_on) AS INTEGER)
                   AS days_overdue
        FROM invoices
        WHERE status IN ('sent', 'part_paid') AND due_on < ?
        ORDER BY days_overdue DESC, code
        """,
        (day, day),
    )
    for row in rows:
        overdue = int(row["days_overdue"])
        row["chase_step"] = (
            "final_demand" if overdue > 60 else "second_notice" if overdue > 30 else "reminder"
        )
    return rows


def duplicate_invoice_candidates(conn: Conn) -> list[dict[str, Any]]:
    """Invoice pairs that look like the same bill sent twice.

    Same customer, same amount, issued within a week:
    finance reviews the pairs before a customer is
    chased for a duplicate.
    """
    return query_dicts(
        conn,
        """
        SELECT a.code AS first_code, b.code AS second_code,
               a.customer, a.amount_cents,
               a.issued_on AS first_issued, b.issued_on AS second_issued
        FROM invoices a
        JOIN invoices b ON b.id > a.id
          AND lower(b.customer) = lower(a.customer)
          AND b.amount_cents = a.amount_cents
          AND abs(julianday(b.issued_on) - julianday(a.issued_on)) <= 7
        WHERE a.status != 'cancelled' AND b.status != 'cancelled'
        ORDER BY a.issued_on, a.code
        """,
    )


def allocate_customer_payment(
    conn: Conn,
    *,
    actor: str,
    customer: str,
    amount_cents: int,
    paid_on: str,
    now: Stamp = None,
) -> list[dict[str, Any]]:
    """Apply one payment across a customer's oldest invoices.

    Allocation is oldest-due first and refuses to take
    more than the customer owes, so a lump sum cannot
    silently become a credit balance nobody recorded.
    """
    if amount_cents <= 0:
        raise conflict("payment_amount_required", "a payment needs an amount")
    rows = query_dicts(
        conn,
        """
        SELECT id, code, amount_cents - paid_cents AS outstanding_cents
        FROM invoices
        WHERE lower(customer) = lower(?) AND status IN ('sent', 'part_paid')
        ORDER BY due_on, code
        """,
        (customer.strip(),),
    )
    owed = sum(int(row["outstanding_cents"]) for row in rows)
    if amount_cents > owed:
        raise conflict("payment_overpays", "payment exceeds the outstanding")
    remaining = amount_cents
    allocations = []
    for row in rows:
        if remaining == 0:
            break
        applied = min(remaining, int(row["outstanding_cents"]))
        record_payment(
            conn,
            actor=actor,
            paid_on=paid_on,
            invoice_id=int(row["id"]),
            now=now,
            amount_cents=applied,
        )
        allocations.append({"code": row["code"], "applied_cents": applied})
        remaining -= applied
    return allocations


def invoice_ageing_buckets(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Outstanding invoices grouped into ageing buckets."""
    day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT CASE
                 WHEN due_on >= ? THEN 'current'
                 WHEN julianday(?) - julianday(due_on) <= 30 THEN '1-30'
                 WHEN julianday(?) - julianday(due_on) <= 60 THEN '31-60'
                 ELSE 'over-60'
               END AS bucket,
               COUNT(*) AS invoices,
               SUM(amount_cents - paid_cents) AS outstanding_cents
        FROM invoices
        WHERE status IN ('sent', 'part_paid')
        GROUP BY bucket
        ORDER BY MIN(due_on)
        """,
        (day, day, day),
    )


def bill_ageing_buckets(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Payable bills grouped by how long they have waited."""
    ageing_day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT CASE
                 WHEN due_on >= ? THEN 'not-due'
                 WHEN julianday(?) - julianday(due_on) <= 30 THEN 'due-30'
                 ELSE 'due-over-30'
               END AS bucket,
               COUNT(*) AS bills,
               SUM(amount_cents - paid_cents) AS payable_cents
        FROM bills
        WHERE status IN ('received', 'approved', 'part_paid')
        GROUP BY bucket
        ORDER BY MIN(due_on)
        """,
        (ageing_day, ageing_day),
    )
