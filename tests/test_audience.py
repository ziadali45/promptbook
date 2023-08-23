"""Audience: patrons, memberships, group and access bookings."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, make_performance, raises_code
from promptbook.audience import (
    create_access_booking,
    create_group_booking,
    create_membership,
    create_patron,
    expiring_memberships,
    house_summary,
    mailing_list,
)


def test_patron_consent_mailing(db: sqlite3.Connection) -> None:
    act(
        create_patron,
        db,
        code="PAT-ADA",
        name="Ada",
        email="ada@example.org",
        consent_email=True,
    )
    act(create_patron, db, code="PAT-BOB", name="Bob", email="bob@example.org")
    assert [row["code"] for row in mailing_list(db, channel="email")] == ["PAT-ADA"]
    assert mailing_list(db, channel="post") == []
    with raises_code("mailing_channel_invalid"):
        mailing_list(db, channel="sms")


def test_membership_overlap_and_expiry(db: sqlite3.Connection) -> None:
    patron = act(create_patron, db, code="PAT-ADA", name="Ada")
    act(
        create_membership,
        db,
        patron.id,
        starts_on="2027-01-01",
        ends_on="2027-12-31",
        tier="friend",
        fee_cents="50.00",
    )
    with raises_code("membership_overlap"):
        act(
            create_membership,
            db,
            patron.id,
            starts_on="2027-06-01",
            ends_on="2028-05-31",
            tier="friend",
        )
    expiring = expiring_memberships(db, as_of="2027-12-01", days=45)
    assert expiring[0]["patron_name"] == "Ada"
    assert expiring[0]["days_left"] == 30
    assert expiring_memberships(db, as_of="2027-01-01", days=30) == []
