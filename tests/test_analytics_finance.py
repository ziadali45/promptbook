"""Finance analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import raises_code, seed_row
from promptbook.analytics_finance import payables_by_supplier, receivables_by_customer


def _invoice(db: sqlite3.Connection, code: str, due: str, amount: int, paid: int) -> None:
    seed_row(
        db,
        "invoices",
        code=code,
        customer="School",
        issued_on="2027-02-01",
        due_on=due,
        amount_cents=amount,
        paid_cents=paid,
        status="part_paid" if paid else "sent",
    )


def test_receivables_overdue_share(db: sqlite3.Connection) -> None:
    _invoice(db, "INV-A", "2027-03-01", 10000, 2500)
    _invoice(db, "INV-B", "2027-04-01", 5000, 0)
    rows = receivables_by_customer(db, as_of="2027-03-15")
    assert rows[0]["customer"] == "School"
    assert rows[0]["outstanding_cents"] == 12500
    assert rows[0]["overdue_cents"] == 7500
    assert rows[0]["overdue_bp"] == 6000
    with raises_code("as_of_invalid"):
        receivables_by_customer(db, as_of="15-03-2027")


def test_payables_overdue_and_disputed(db: sqlite3.Connection) -> None:
    for due, amount, status in (
        ("2027-03-01", 8000, "approved"),
        ("2027-04-01", 2000, "disputed"),
    ):
        seed_row(
            db,
            "bills",
            supplier="Yard",
            received_on="2027-02-01",
            due_on=due,
            amount_cents=amount,
            paid_cents=0,
            status=status,
        )
    rows = payables_by_supplier(db, as_of="2027-03-15")
    assert rows[0]["outstanding_cents"] == 10000
    assert rows[0]["overdue_bp"] == 8000
    assert rows[0]["disputed_bills"] == 1
