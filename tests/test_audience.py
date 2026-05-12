"""Audience: patrons, memberships, group and access bookings."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, make_performance, raises_code
from promptbook.access_bookings import create_access_booking
from promptbook.audience import (
    create_group_booking,
    create_membership,
    create_patron,
    expiring_memberships,
    house_summary,
    mailing_list,
    set_patron_active,
)
from promptbook.mailing import (
    create_mailing_list,
    create_subscription,
    create_survey,
    survey_summary,
)
from promptbook.productions import Production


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


def test_group_and_access_capacity(db: sqlite3.Connection) -> None:
    _audience_production, audience_performance = make_performance(db, capacity=20)
    with raises_code("group_too_small"):
        act(
            create_group_booking,
            db,
            audience_performance,
            organiser="School",
            seats=4,
        )
    act(
        create_group_booking,
        db,
        audience_performance,
        organiser="School",
        seats=16,
        deposit_cents="100.00",
    )
    with raises_code("access_companions"):
        act(
            create_access_booking,
            db,
            audience_performance,
            kind="wheelchair",
            seats=1,
            companion_seats=2,
        )
    act(
        create_access_booking,
        db,
        audience_performance,
        kind="wheelchair",
        seats=2,
        companion_seats=2,
    )
    summary = house_summary(db, audience_performance)
    assert summary["seats_taken"] == 20
    assert summary["seats_free"] == 0
    with raises_code("group_over_capacity"):
        act(
            create_group_booking,
            db,
            audience_performance,
            organiser="Late group",
            seats=8,
        )


def test_audience_cli(cli: CliRunner) -> None:
    patron = cli.ok(
        "patrons",
        "add",
        "--code",
        "PAT-ADA",
        "--name",
        "Ada",
        "--email",
        "ada@example.org",
        "--consent-email",
        "yes",
    )
    mailing = cli.ok("patrons", "mailing", "--channel", "email")
    assert mailing["items"][0]["code"] == "PAT-ADA"
    membership = cli.ok(
        "memberships",
        "add",
        "--id",
        str(patron["id"]),
        "--starts-on",
        "2027-01-01",
        "--ends-on",
        "2027-12-31",
        "--tier",
        "friend",
        "--fee-cents",
        "50.00",
    )
    assert membership["status"] == "active"
    expiring = cli.ok("memberships", "expiring", "--as-of", "2027-12-15", "--days", "30")
    assert expiring["total"] == 1


def test_survey_and_subscription(db: sqlite3.Connection, production: Production) -> None:
    patron = act(create_patron, db, code="PAT-ADA", name="Ada", consent_email=True)
    act(
        create_survey,
        db,
        production.id,
        submitted_on="2027-03-10",
        patron_id=patron.id,
        rating=5,
        recommend=True,
    )
    act(
        create_survey,
        db,
        production.id,
        submitted_on="2027-03-11",
        rating=3,
        recommend=False,
    )
    summary = survey_summary(db, production.id)
    assert summary["responses"] == 2
    assert summary["mean_rating"] == 4.0
    assert summary["recommend_percent"] == 50.0
    mailing = act(create_mailing_list, db, code="NEWS", name="Newsletter")
    act(
        create_subscription,
        db,
        mailing.id,
        patron_id=patron.id,
        subscribed_on="2027-03-12",
    )
    with raises_code("subscription_exists"):
        act(
            create_subscription,
            db,
            mailing.id,
            patron_id=patron.id,
            subscribed_on="2027-03-13",
        )


def test_audience_guards(db: sqlite3.Connection) -> None:
    patron = act(create_patron, db, code="PAT-ADA", name="Ada")
    act(set_patron_active, db, patron.id, active=False)
    with raises_code("patron_inactive"):
        act(
            create_membership,
            db,
            patron.id,
            starts_on="2027-01-01",
            ends_on="2027-12-31",
        )
    with raises_code("expiry_window_invalid"):
        expiring_memberships(db, as_of="2027-01-01", days=400)
    _audience_production, audience_performance = make_performance(db, capacity=10)
    with raises_code("group_too_small"):
        act(create_group_booking, db, audience_performance, organiser="School", seats=4)
    with raises_code("group_over_capacity"):
        act(
            create_group_booking,
            db,
            audience_performance,
            organiser="School",
            seats=11,
        )
    with raises_code("access_companions"):
        act(
            create_access_booking,
            db,
            audience_performance,
            kind="wheelchair",
            seats=1,
            companion_seats=2,
        )
    with raises_code("access_over_capacity"):
        act(
            create_access_booking,
            db,
            audience_performance,
            kind="wheelchair",
            seats=6,
            companion_seats=6,
        )
