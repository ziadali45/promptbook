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
