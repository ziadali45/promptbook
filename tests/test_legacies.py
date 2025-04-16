"""Legacy pledges and receipts."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, raises_code
from promptbook.analytics_season import legacy_pipeline
from promptbook.legacies import (
    LegacyPledge,
    get_pledge,
    list_pledges,
    list_receipts,
    pledges_by_status,
    receipts_by_year,
    record_pledge,
    record_receipt,
    reverse_receipt,
    set_pledge_status,
    set_receipt_status,
    update_pledge,
    update_receipt,
)


def _estate_pledge(conn: sqlite3.Connection) -> LegacyPledge:
    return act(
        record_pledge,
        conn,
        code="LEG-ESTATE",
        donor_name="Estate of Edith Example",
        estimated_cents=5000000,
        solicitor="Example Solicitors",
        pledged_on="2026-11-01",
    )


def test_receipt_moves_pledge_total(db: sqlite3.Connection) -> None:
    pledge = _estate_pledge(db)
    assert pledge.outstanding_cents == 5000000
    with raises_code("legacy_not_in_probate"):
        act(
            record_receipt,
            db,
            pledge.id,
            received_on="2027-02-01",
            amount_cents=1000000,
        )
    act(set_pledge_status, db, pledge.id, status="notified")
    act(set_pledge_status, db, pledge.id, status="probate")
    receipt = act(
        record_receipt,
        db,
        pledge.id,
        received_on="2027-02-01",
        amount_cents=2000000,
        estate_reference="EST-2027-1",
    )
    assert receipt.counted
    assert get_pledge(db, pledge.id).received_cents == 2000000
    assert list_receipts(db, pledge.id, status="received").total == 1
    act(set_pledge_status, db, pledge.id, status="received")


def test_legacy_guards_reports_and_reversal(db: sqlite3.Connection) -> None:
    pledge = _estate_pledge(db)
    act(set_pledge_status, db, pledge.id, status="notified")
    act(set_pledge_status, db, pledge.id, status="probate")
    with raises_code("legacy_probate_open"):
        act(set_pledge_status, db, pledge.id, status="closed")
    with raises_code("legacy_receipt_over_estimate"):
        act(
            record_receipt,
            db,
            pledge.id,
            received_on="2027-02-01",
            amount_cents=6000000,
        )
    receipt = act(
        record_receipt,
        db,
        pledge.id,
        received_on="2027-02-01",
        amount_cents=1000000,
    )
    with raises_code("legacy_reverse_via_reverse"):
        act(set_receipt_status, db, receipt.id, status="reversed")
    assert pledges_by_status(db)[0]["received_cents"] == 1000000
    assert receipts_by_year(db)[0]["receipt_year"] == "2027"
    assert legacy_pipeline(db)[0]["received_bp"] == 2000
    act(update_receipt, db, receipt.id, estate_reference="EST-9")
    reversed_receipt = act(reverse_receipt, db, receipt.id)
    assert not reversed_receipt.counted
    assert get_pledge(db, pledge.id).received_cents == 0
    assert list_pledges(db, status="probate").total == 1
    renamed = act(update_pledge, db, pledge.id, donor_name="Estate of Edith Example")
    assert renamed.code == "LEG-ESTATE"
