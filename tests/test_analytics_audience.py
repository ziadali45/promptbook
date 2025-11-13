"""Audience analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import make_performance, make_person, make_production, raises_code, seed_row
from promptbook.analytics_audience import (
    access_by_kind,
    group_booking_pressure,
    lost_property_ageing,
    mailing_list_health,
    membership_by_tier,
    membership_renewal_forecast,
    patron_consent_mix,
    survey_by_production,
    usher_coverage,
)
from promptbook.analytics_patrons import (
    group_deposit_exposure,
    patron_kind_mix,
    survey_recommend_share,
    usher_no_show_rate,
)
from promptbook.productions import Production


def _member(db: sqlite3.Connection, code: str, tier: str, ends: str, fee: int) -> None:
    patron = seed_row(db, "patrons", code=code, name=code)
    seed_row(
        db,
        "memberships",
        patron_id=patron,
        tier=tier,
        starts_on="2027-01-01",
        ends_on=ends,
        fee_cents=fee,
        status="active",
    )


def test_membership_tiers_and_expiry(db: sqlite3.Connection) -> None:
    _member(db, "PAT-1", "friend", "2027-03-20", 3000)
    _member(db, "PAT-2", "friend", "2027-12-31", 3000)
    _member(db, "PAT-3", "patron", "2027-12-31", 12000)
    rows = membership_by_tier(db, as_of="2027-03-01")
    assert rows[0]["tier"] == "friend"
    assert rows[0]["members"] == 2
    assert rows[0]["fees_cents"] == 6000
    assert rows[0]["expiring_soon"] == 1
    assert rows[0]["member_share_bp"] == 6666
    assert membership_by_tier(db, as_of="2026-01-01") == []


def test_survey_by_production(db: sqlite3.Connection, production: Production) -> None:
    for rating, recommend in ((5, 1), (4, 1), (2, 0)):
        seed_row(
            db,
            "surveys",
            production_id=production.id,
            submitted_on="2027-03-05",
            rating=rating,
            recommend=recommend,
        )
    rows = survey_by_production(db, since="2027-03-01", until="2027-03-31")
    assert rows[0]["responses"] == 3
    assert rows[0]["rating_x100"] == 367
    assert rows[0]["recommend_bp"] == 6666
    assert rows[0]["delighted"] == 2


def test_access_by_kind(db: sqlite3.Connection) -> None:
    _production, perf = make_performance(db)
    seed_row(
        db,
        "access_bookings",
        performance_id=perf,
        kind="wheelchair",
        seats=4,
        companion_seats=2,
        status="confirmed",
    )
    seed_row(
        db, "access_bookings", performance_id=perf, kind="captioned", seats=6, status="requested"
    )
    rows = access_by_kind(db, since="2027-03-01", until="2027-03-31")
    assert rows[0]["kind"] == "captioned"
    assert rows[0]["awaiting"] == 1
    assert rows[1]["companion_seats"] == 2


def test_group_booking_pressure(db: sqlite3.Connection) -> None:
    _production, perf = make_performance(db, capacity=40)
    seed_row(
        db,
        "group_bookings",
        performance_id=perf,
        organiser="School",
        seats=10,
        deposit_cents=5000,
        status="confirmed",
    )
    rows = group_booking_pressure(db, since="2027-03-01", until="2027-03-31")
    assert rows[0]["group_seats"] == 10
    assert rows[0]["group_share_bp"] == 2500
    assert rows[0]["deposits_cents"] == 5000


def test_patron_consent_mix(db: sqlite3.Connection) -> None:
    seed_row(db, "patrons", code="PAT-A", name="A", kind="member", consent_email=1)
    seed_row(db, "patrons", code="PAT-B", name="B", kind="member", consent_post=1)
    mix = patron_consent_mix(db)
    assert mix[0]["patrons"] == 2
    assert mix[0]["email_bp"] == 5000
    assert mix[0]["no_consent"] == 0


def test_mailing_list_health(db: sqlite3.Connection) -> None:
    mailing = seed_row(db, "mailing_lists", code="LIST-1", name="News")
    for code, status in (("PAT-1", "subscribed"), ("PAT-2", "unsubscribed")):
        patron = seed_row(db, "patrons", code=code, name=code, consent_email=1)
        seed_row(
            db,
            "list_subscriptions",
            list_id=mailing,
            patron_id=patron,
            status=status,
            subscribed_on="2027-01-01",
        )
    health = mailing_list_health(db)
    assert health[0]["subscribed"] == 1
    assert health[0]["churn_bp"] == 5000


def test_usher_coverage(db: sqlite3.Connection) -> None:
    _production, perf = make_performance(db, capacity=40)
    usher = make_person(db, code="PER-USH", name="Uma", kind="front_of_house")
    seed_row(
        db,
        "usher_shifts",
        performance_id=perf,
        person_id=usher.id,
        starts_at="18:30",
        ends_at="22:00",
        status="worked",
    )
    coverage = usher_coverage(db, since="2027-03-01", until="2027-03-31")
    assert coverage[0]["worked"] == 1
    assert coverage[0]["seats_per_usher"] == 40


def test_lost_property_ageing(db: sqlite3.Connection) -> None:
    seed_row(
        db,
        "lost_property",
        found_on="2026-11-01",
        description="Scarf",
        location="cloakroom",
        status="held",
    )
    ageing = lost_property_ageing(db, as_of="2027-03-01")
    assert ageing[0]["over_90_days"] == 1
    assert ageing[0]["stale_bp"] == 10000


def test_membership_renewal_forecast(db: sqlite3.Connection) -> None:
    _member(db, "PAT-R1", "friend", "2027-04-15", 3000)
    _member(db, "PAT-R2", "friend", "2027-12-31", 3000)
    forecast = membership_renewal_forecast(db, as_of="2027-03-01", horizon_days=90)
    assert forecast[0]["expiring"] == 1
    assert forecast[0]["fees_at_risk_cents"] == 3000
    with raises_code("horizon_invalid"):
        membership_renewal_forecast(db, as_of="2027-03-01", horizon_days=0)


def test_group_deposit_exposure(db: sqlite3.Connection) -> None:
    _show, perf = make_performance(db, capacity=80)
    seed_row(
        db,
        "group_bookings",
        performance_id=perf,
        organiser="School",
        seats=30,
        deposit_cents=15000,
        status="held",
    )
    seed_row(
        db,
        "group_bookings",
        performance_id=perf,
        organiser="Club",
        seats=10,
        deposit_cents=5000,
        status="confirmed",
    )
    holds = group_deposit_exposure(db, as_of="2027-02-01")
    by_status = {hold["status"]: hold for hold in holds}
    assert by_status["held"]["seat_share_bp"] == 7500
    assert by_status["confirmed"]["deposits_cents"] == 5000


def test_survey_recommend_share(db: sqlite3.Connection) -> None:
    hit = make_production(db, code="PROD-HIT", title="Hit Show")
    for rating, recommend in ((5, 1), (4, 1), (5, 1), (2, 0)):
        seed_row(
            db,
            "surveys",
            production_id=hit.id,
            submitted_on="2027-03-10",
            rating=rating,
            recommend=recommend,
        )
    verdicts = survey_recommend_share(db, since="2027-03-01", until="2027-03-31")
    assert verdicts[0]["recommend_bp"] == 7500
    assert verdicts[0]["rating_x100"] == 400


def test_patron_kind_mix(db: sqlite3.Connection) -> None:
    for code, consent in (("PAT-1", 1), ("PAT-2", 1), ("PAT-3", 1), ("PAT-4", 0)):
        seed_row(
            db,
            "patrons",
            code=code,
            name=code,
            kind="individual",
            email=f"{code.lower()}@example.org",
            consent_email=consent,
        )
    kinds = patron_kind_mix(db)
    assert kinds[0]["patrons"] == 4
    assert kinds[0]["email_consent_bp"] == 7500


def test_usher_no_show_rate(db: sqlite3.Connection) -> None:
    _show, perf = make_performance(db, capacity=70)
    usher = make_person(db, code="PER-USHER", name="Ute Usher", kind="front_of_house")
    for status in ("worked", "worked", "worked", "no_show"):
        seed_row(
            db,
            "usher_shifts",
            performance_id=perf,
            person_id=usher.id,
            role="door",
            starts_at="18:30",
            ends_at="22:30",
            status=status,
        )
    reliability = usher_no_show_rate(db, since="2027-03-01", until="2027-03-31")
    assert reliability[0]["no_show_bp"] == 2500
    assert reliability[0]["worked"] == 3
