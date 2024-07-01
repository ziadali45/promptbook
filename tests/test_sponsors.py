"""Sponsors and promised benefits."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.sponsors import (
    create_sponsor,
    list_benefits,
    promise_benefit,
    receive_sponsorship,
    set_sponsor_status,
)


def test_pledge_receipt_and_benefit(db: sqlite3.Connection) -> None:
    bank = act(
        create_sponsor,
        db,
        code="SP-BANK",
        name="City Bank",
        tier="presenting",
        pledged_cents=500_000,
        starts_on="2027-01-01",
        ends_on="2027-12-31",
    )
    assert bank.outstanding_cents == 500_000
    act(set_sponsor_status, db, bank.id, status="confirmed")
    paid = act(receive_sponsorship, db, bank.id, amount_cents=200_000)
    assert paid.received_cents == 200_000
    with raises_code("sponsor_overreceived"):
        act(receive_sponsorship, db, bank.id, amount_cents=400_000)
    benefit = act(
        promise_benefit,
        db,
        bank.id,
        benefit="Programme credit",
        due_on="2027-03-01",
    )
    assert benefit.status == "promised"
    assert len(list_benefits(db, bank.id).items) == 1
