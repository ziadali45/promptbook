"""Finance analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import raises_code, seed_row
from promptbook.analytics_finance import (
    account_activity,
    bank_reconciliation_health,
    donations_by_campaign,
    grant_pipeline,
    journal_activity,
    payables_by_supplier,
    payment_mix,
    period_comparison,
    receivables_by_customer,
)
from promptbook.analytics_funding import (
    disputed_bill_exposure,
    donor_retention,
    grant_restriction_mix,
    invoice_ageing_buckets,
)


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


def test_grant_pipeline(db: sqlite3.Connection) -> None:
    seed_row(
        db,
        "grants",
        code="GR-1",
        funder="Arts Council",
        amount_cents=20000,
        received_cents=5000,
        restricted=1,
        status="receiving",
    )
    rows = grant_pipeline(db)
    assert rows[0]["received_bp"] == 2500
    assert rows[0]["outstanding_cents"] == 15000
    assert rows[0]["restricted_grants"] == 1


def test_donations_by_campaign(db: sqlite3.Connection) -> None:
    donor = seed_row(db, "donors", name="Pat")
    for amount in (3000, 1000):
        seed_row(
            db,
            "donations",
            donor_id=donor,
            donated_on="2027-03-05",
            amount_cents=amount,
            campaign="spring",
            status="received",
        )
    rows = donations_by_campaign(db, since="2027-03-01", until="2027-03-31")
    assert rows[0]["received_cents"] == 4000
    assert rows[0]["average_cents"] == 2000
    assert rows[0]["donors"] == 1


def test_journal_activity(db: sqlite3.Connection) -> None:
    account = seed_row(db, "accounts", code="ACC-1", name="Box office", kind="income")
    entry = seed_row(db, "journal_entries", entry_on="2027-03-10", status="posted")
    seed_row(
        db, "journal_lines", entry_id=entry, account_id=account, debit_cents=700, credit_cents=0
    )
    seed_row(
        db, "journal_lines", entry_id=entry, account_id=account, debit_cents=0, credit_cents=700
    )
    activity = journal_activity(db, since="2027-03-01", until="2027-03-31")
    assert activity[0]["entries"] == 1
    assert activity[0]["balanced"] is True


def test_bank_reconciliation_health(db: sqlite3.Connection) -> None:
    account = seed_row(db, "bank_accounts", code="BANK-1", name="Main")
    statement = seed_row(
        db,
        "bank_statements",
        bank_account_id=account,
        period_start="2027-03-01",
        period_end="2027-03-31",
    )
    for status, amount in (("matched", 5000), ("unmatched", -1200)):
        seed_row(
            db,
            "bank_lines",
            statement_id=statement,
            line_on="2027-03-10",
            description=status,
            amount_cents=amount,
            status=status,
        )
    health = bank_reconciliation_health(db)
    assert health[0]["matched_bp"] == 5000
    assert health[0]["unmatched_cents"] == -1200


def test_account_activity(db: sqlite3.Connection) -> None:
    account = seed_row(db, "accounts", code="ACC-9", name="Rent", kind="expense")
    entry = seed_row(db, "journal_entries", entry_on="2027-03-10", status="posted")
    seed_row(
        db, "journal_lines", entry_id=entry, account_id=account, debit_cents=900, credit_cents=100
    )
    activity = account_activity(db, since="2027-03-01", until="2027-03-31")
    assert activity[0]["net_cents"] == 800
    assert activity[0]["lines"] == 1


def test_payment_mix(db: sqlite3.Connection) -> None:
    for kind, amount in (("invoice", 5000), ("bill", 2000)):
        seed_row(
            db,
            "payments",
            kind=kind,
            paid_on="2027-03-10",
            amount_cents=amount,
            method="bank_transfer",
        )
    mix = payment_mix(db, since="2027-03-01", until="2027-03-31")
    assert mix[0]["received_cents"] == 5000
    assert mix[0]["net_cents"] == 3000


def test_period_comparison(db: sqlite3.Connection) -> None:
    donor = seed_row(db, "donors", name="Pat")
    seed_row(
        db,
        "donations",
        donor_id=donor,
        donated_on="2027-03-05",
        amount_cents=4000,
        status="received",
    )
    seed_row(
        db,
        "donations",
        donor_id=donor,
        donated_on="2027-02-05",
        amount_cents=1000,
        status="received",
    )
    comparison = period_comparison(
        db,
        since="2027-03-01",
        until="2027-03-31",
        prior_since="2027-02-01",
        prior_until="2027-02-28",
    )
    assert comparison["delta_cents"]["donations_cents"] == 3000
    assert comparison["current"]["donations_cents"] == 4000


def test_donor_retention(db: sqlite3.Connection) -> None:
    ada = seed_row(db, "donors", name="Ada")
    bob = seed_row(db, "donors", name="Bob")
    seed_row(
        db, "donations", donor_id=ada, donated_on="2027-01-05", amount_cents=1000, status="received"
    )
    for donor in (ada, bob):
        seed_row(
            db,
            "donations",
            donor_id=donor,
            donated_on="2027-03-05",
            amount_cents=2000,
            status="received",
        )
    result = donor_retention(db, since="2027-03-01", until="2027-03-31")
    assert result["retention_bp"] == 5000
    assert result["new_donors"] == 1


def test_grant_restriction_mix(db: sqlite3.Connection) -> None:
    seed_row(
        db,
        "grants",
        code="GRANT-R",
        funder="Arts Council",
        amount_cents=100000,
        received_cents=25000,
        restricted=1,
        status="receiving",
    )
    seed_row(
        db,
        "grants",
        code="GRANT-U",
        funder="City",
        amount_cents=40000,
        received_cents=40000,
        restricted=0,
        status="awarded",
    )
    mix = grant_restriction_mix(db)
    assert mix[0]["restricted"] == 1
    assert mix[0]["pending_cents"] == 75000
    assert mix[0]["received_bp"] == 2500
    assert mix[1]["received_bp"] == 10000


def test_invoice_ageing_buckets_ordered(db: sqlite3.Connection) -> None:
    seed_row(
        db,
        "invoices",
        code="INV-NEW",
        customer="City",
        issued_on="2027-03-01",
        due_on="2027-03-20",
        amount_cents=10000,
        paid_cents=0,
        status="sent",
    )
    seed_row(
        db,
        "invoices",
        code="INV-OLD",
        customer="City",
        issued_on="2026-11-01",
        due_on="2026-11-20",
        amount_cents=30000,
        paid_cents=0,
        status="sent",
    )
    buckets = invoice_ageing_buckets(db, as_of="2027-03-10")
    assert [bucket["bucket"] for bucket in buckets] == ["current", "over-90"]
    assert buckets[1]["share_bp"] == 7500


def test_disputed_bill_exposure(db: sqlite3.Connection) -> None:
    seed_row(
        db,
        "bills",
        supplier="TimberCo",
        received_on="2027-01-05",
        due_on="2027-02-01",
        amount_cents=40000,
        paid_cents=10000,
        status="disputed",
    )
    seed_row(
        db,
        "bills",
        supplier="PaintCo",
        received_on="2027-01-06",
        due_on="2027-02-02",
        amount_cents=10000,
        paid_cents=0,
        status="disputed",
    )
    disputes = disputed_bill_exposure(db, as_of="2027-03-01")
    assert disputes[0]["supplier"] == "TimberCo"
    assert disputes[0]["disputed_cents"] == 30000
    assert disputes[0]["dispute_share_bp"] == 7500
