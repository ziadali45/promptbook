"""Legacy pledges and receipts."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.legacies import (
    LegacyPledge,
    get_pledge,
    list_pledges,
    list_receipts,
    record_pledge,
    record_receipt,
    set_pledge_status,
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
