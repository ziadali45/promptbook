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


def test_overdue_escalation(db: sqlite3.Connection) -> None:
    from promptbook.invoices import overdue_escalation, set_invoice_status

    invoice_id = _invoice(db, "INV-9", "10.00")
    act(set_invoice_status, db, invoice_id, status="sent")
    rows = overdue_escalation(db, as_of="2027-04-15")
    assert rows[0]["code"] == "INV-9"
    assert rows[0]["chase_step"] == "final_demand"
    assert rows[0]["days_overdue"] == 70


def test_duplicate_invoice_candidates(db: sqlite3.Connection) -> None:
    from promptbook.invoices import duplicate_invoice_candidates

    _invoice(db, "INV-1", "100.00")
    _invoice(db, "INV-2", "100.00")
    _invoice(db, "INV-3", "50.00")
    candidates = duplicate_invoice_candidates(db)
    assert len(candidates) == 1
    assert candidates[0]["second_code"] == "INV-2"


def test_allocate_customer_payment(db: sqlite3.Connection) -> None:
    from promptbook.invoices import allocate_customer_payment, set_invoice_status

    first = _invoice(db, "INV-1", "100.00")
    second = _invoice(db, "INV-2", "50.00")
    act(set_invoice_status, db, first, status="sent")
    act(set_invoice_status, db, second, status="sent")
    allocations = act(
        allocate_customer_payment,
        db,
        customer="Grand Theatre",
        amount_cents=12000,
        paid_on="2027-02-10",
    )
    assert allocations == [
        {"code": "INV-1", "applied_cents": 10000},
        {"code": "INV-2", "applied_cents": 2000},
    ]


def test_invoice_ageing_buckets(db: sqlite3.Connection) -> None:
    from promptbook.invoices import invoice_ageing_buckets, set_invoice_status

    invoice_id = _invoice(db, "INV-7", "10.00")
    act(set_invoice_status, db, invoice_id, status="sent")
    buckets = invoice_ageing_buckets(db, as_of="2027-02-20")
    assert buckets == [{"bucket": "1-30", "invoices": 1, "outstanding_cents": 1000}]


def test_bill_ageing_buckets(db: sqlite3.Connection) -> None:
    from promptbook.invoices import bill_ageing_buckets, create_bill

    act(
        create_bill,
        db,
        supplier="Timber Yard",
        received_on="2027-01-06",
        due_on="2027-02-05",
        amount_cents="40.00",
    )
    bill_buckets = bill_ageing_buckets(db, as_of="2027-02-20")
    assert bill_buckets[0]["bucket"] == "due-30"
    assert bill_buckets[0]["payable_cents"] == 4000


def test_issue_credit_note(db: sqlite3.Connection) -> None:
    from promptbook.credit_notes import issue_credit_note, list_credit_notes
    from promptbook.invoices import get_invoice, set_invoice_status

    invoice_id = _invoice(db, "INV-11", "100.00")
    act(set_invoice_status, db, invoice_id, status="sent")
    note = act(
        issue_credit_note,
        db,
        invoice_id,
        amount_cents=2500,
        issued_on="2027-02-01",
        reason="Damaged programme stock",
    )
    assert note.amount_cents == 2500
    assert get_invoice(db, invoice_id).amount_cents == 7500
    assert list_credit_notes(db, invoice_id).total == 1


def test_collection_efficiency(db: sqlite3.Connection) -> None:
    from promptbook.invoices import record_payment, set_invoice_status
    from promptbook.receivables_reports import collection_efficiency

    invoice_id = _invoice(db, "INV-21", "100.00")
    act(set_invoice_status, db, invoice_id, status="sent")
    act(record_payment, db, paid_on="2027-02-01", invoice_id=invoice_id, amount_cents=4000)
    report = collection_efficiency(db, as_of="2027-03-01")
    assert report["billed_cents"] == 10000
    assert report["collected_bp"] == 4000
    assert report["overdue_cents"] == 6000
    assert report["overdue_bp"] == 10000


def test_payment_lag(db: sqlite3.Connection) -> None:
    from promptbook.invoices import record_payment, set_invoice_status
    from promptbook.receivables_reports import payment_lag

    invoice_id = _invoice(db, "INV-31", "100.00")
    act(set_invoice_status, db, invoice_id, status="sent")
    act(record_payment, db, paid_on="2027-02-04", invoice_id=invoice_id, amount_cents=10000)
    rows = payment_lag(db)
    assert rows[0]["customer"] == "Grand Theatre"
    assert rows[0]["avg_days"] == 30
    assert rows[0]["paid_cents"] == 10000


def test_customer_concentration(db: sqlite3.Connection) -> None:
    from promptbook.invoices import set_invoice_status
    from promptbook.receivables_reports import customer_concentration

    first = _invoice(db, "INV-41", "100.00")
    second = _invoice(db, "INV-42", "50.00")
    act(set_invoice_status, db, first, status="sent")
    act(set_invoice_status, db, second, status="sent")
    report = customer_concentration(db)
    assert report["customers"] == 1
    assert report["largest_share_bp"] == 10000
    assert report["outstanding_cents"] == 15000


def test_due_next_days(db: sqlite3.Connection) -> None:
    from promptbook.invoices import set_invoice_status
    from promptbook.receivables_reports import due_next_days

    invoice_id = _invoice(db, "INV-51", "100.00")
    act(set_invoice_status, db, invoice_id, status="sent")
    report = due_next_days(db, as_of="2027-01-25", days=14)
    assert report["invoices_due"] == 1
    assert report["incoming_cents"] == 10000
    assert report["net_cents"] == 10000


def test_credit_note_guards(db: sqlite3.Connection) -> None:
    from conftest import refuses
    from promptbook.credit_notes import issue_credit_note
    from promptbook.invoices import set_invoice_status

    invoice_id = _invoice(db, "INV-CREDIT", "100.00")
    refuses(
        "invoice_not_creditable",
        issue_credit_note,
        db,
        invoice_id,
        amount_cents=100,
        issued_on="2027-01-10",
    )
    act(set_invoice_status, db, invoice_id, status="sent")
    refuses(
        "credit_amount_required",
        issue_credit_note,
        db,
        invoice_id,
        amount_cents=0,
        issued_on="2027-01-10",
    )
    refuses(
        "credit_exceeds_outstanding",
        issue_credit_note,
        db,
        invoice_id,
        amount_cents=999999,
        issued_on="2027-01-10",
    )


def test_payment_guards(db: sqlite3.Connection) -> None:
    from conftest import raises_code, refuses
    from promptbook.invoices import (
        allocate_customer_payment,
        customer_statement,
        record_payment,
        supplier_statement,
    )

    invoice_id = _invoice(db, "INV-PAY", "100.00")
    refuses("payment_parent_required", record_payment, db, paid_on="2027-01-10", amount_cents=100)
    refuses(
        "payment_amount_required",
        record_payment,
        db,
        paid_on="2027-01-10",
        invoice_id=invoice_id,
        amount_cents=0,
    )
    refuses(
        "invoice_not_payable",
        record_payment,
        db,
        paid_on="2027-01-10",
        invoice_id=invoice_id,
        amount_cents=100,
    )
    with raises_code("customer_required"):
        customer_statement(db, customer="  ")
    with raises_code("supplier_required"):
        supplier_statement(db, supplier="  ")
    refuses(
        "payment_amount_required",
        allocate_customer_payment,
        db,
        customer="Grand Theatre",
        amount_cents=0,
        paid_on="2027-01-10",
    )
    refuses(
        "payment_overpays",
        allocate_customer_payment,
        db,
        customer="Grand Theatre",
        amount_cents=999999,
        paid_on="2027-01-10",
    )


def test_invoice_size_bands(db: sqlite3.Connection) -> None:
    from promptbook.invoices import set_invoice_status
    from promptbook.receivables_reports import invoice_size_bands

    small = _invoice(db, "INV-SMALL", "50.00")
    large = _invoice(db, "INV-LARGE", "2500.00")
    act(set_invoice_status, db, small, status="sent")
    act(set_invoice_status, db, large, status="sent")
    bands = {row["band"]: row for row in invoice_size_bands(db)}
    assert bands["under_100"]["invoices"] == 1
    assert bands["over_1000"]["outstanding_cents"] == 250000
    assert bands["100_to_1000"]["invoices"] == 0
