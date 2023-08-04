"""Donors and donations."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, raises_code
from promptbook.donors import (
    campaign_totals,
    create_donation,
    create_donor,
    donor_totals,
    set_donation_status,
    set_donor_active,
)


def test_donor_totals(db: sqlite3.Connection) -> None:
    donor = act(create_donor, db, name="Pat Friend", kind="individual")
    gift = act(
        create_donation,
        db,
        donor.id,
        donated_on="2027-03-01",
        amount_cents="250.00",
        campaign="spring",
    )
    act(
        create_donation,
        db,
        donor.id,
        donated_on="2027-03-02",
        amount_cents="50.00",
        campaign="spring",
    )
    assert donor_totals(db)[0]["total_cents"] == 30000
    assert campaign_totals(db)[0]["donations"] == 2
    act(set_donation_status, db, gift.id, status="refunded")
    assert donor_totals(db)[0]["total_cents"] == 5000
    act(set_donor_active, db, donor.id, active=False)
    with raises_code("donor_inactive"):
        act(
            create_donation,
            db,
            donor.id,
            donated_on="2027-03-03",
            amount_cents="10.00",
        )


def test_donors_cli(cli: CliRunner) -> None:
    donor = cli.ok("donors", "add", "--name", "Pat Friend")
    gift = cli.ok(
        "donations",
        "add",
        "--donor-id",
        str(donor["id"]),
        "--donated-on",
        "2027-03-01",
        "--amount-cents",
        "250.00",
        "--campaign",
        "spring",
    )
    assert gift["status"] == "received"
    totals = cli.ok("donors", "totals")
    assert totals["items"][0]["total_cents"] == 25000
