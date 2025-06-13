"""Receivables depth: statements, credit, instalments."""

from __future__ import annotations

import sqlite3

from conftest import act
from promptbook.invoices import create_invoice, customer_statement


def _invoice(db: sqlite3.Connection, code: str, amount: str) -> int:
    invoice = act(
        create_invoice,
        db,
        code=code,
        customer="Grand Theatre",
        issued_on="2027-01-05",
        due_on="2027-02-04",
        amount_cents=amount,
    )
    return int(invoice.id)


def test_customer_statement(db: sqlite3.Connection) -> None:
    _invoice(db, "INV-1", "100.00")
    _invoice(db, "INV-2", "50.00")
    statement = customer_statement(db, customer="grand theatre")
    assert statement["outstanding_cents"] == 15000
    assert [row["code"] for row in statement["invoices"]] == ["INV-1", "INV-2"]


def test_supplier_statement(db: sqlite3.Connection) -> None:
    from promptbook.invoices import create_bill, supplier_statement

    act(
        create_bill,
        db,
        supplier="Scene Shop",
        category="set",
        received_on="2027-01-06",
        due_on="2027-02-05",
        amount_cents="75.00",
    )
    statement = supplier_statement(db, supplier="scene shop")
    assert statement["payable_cents"] == 7500
    assert statement["disputed_cents"] == 0
    assert statement["bills"][0]["category"] == "set"
