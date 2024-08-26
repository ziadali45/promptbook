"""Company-operations analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import act, make_person, make_production
from promptbook.analytics_company import (
    audition_funnel,
    insurance_exposure,
    key_risk,
    literary_pipeline,
    media_rights_risk,
    payroll_cost_trend,
    sponsor_pipeline,
    storage_pressure,
    vehicle_fleet,
    voucher_breakage,
    workshop_fill,
)
from promptbook.auditions import book_auditionee, create_session, set_auditionee_status
from promptbook.insurance import create_policy, open_claim
from promptbook.keys import create_key, issue_key
from promptbook.literary import add_report, log_submission
from promptbook.media import create_asset
from promptbook.payroll import add_line, create_run
from promptbook.sponsors import create_sponsor, promise_benefit
from promptbook.storage import create_unit, store_item
from promptbook.vehicles import book_vehicle, create_vehicle, set_booking_status
from promptbook.vouchers import issue_voucher, redeem_voucher
from promptbook.workshops import create_workshop, enrol


def test_audition_funnel(db: sqlite3.Connection) -> None:
    show = make_production(db, code="PROD-FUNNEL", title="Funnel")
    day = act(
        create_session,
        db,
        show.id,
        session_on="2027-02-10",
        starts_at="10:00",
        ends_at="12:00",
    )
    first = act(book_auditionee, db, day.id, name="Ana", slot_at="10:10")
    act(book_auditionee, db, day.id, name="Ben", slot_at="10:30")
    act(set_auditionee_status, db, first.id, status="seen")
    rows = audition_funnel(db, since="2027-02-01", until="2027-02-28")
    assert rows[0]["booked"] == 2
    assert rows[0]["seen"] == 1
    assert rows[0]["seen_bp"] == 5000


def test_payroll_trend_and_voucher_breakage(db: sqlite3.Connection) -> None:
    person = make_person(db, code="PER-TREND", name="Trend Person")
    run = act(
        create_run,
        db,
        code="PAY-TREND",
        period_start="2027-03-01",
        period_end="2027-03-31",
    )
    act(add_line, db, run.id, person.id, gross_cents=100000, deductions_cents=10000)
    trend = payroll_cost_trend(db, since="2027-03-01", until="2027-03-31")
    assert trend[0]["month"] == "2027-03"
    assert trend[0]["net_cents"] == 90000
    gift = act(
        issue_voucher,
        db,
        code="GV-TREND",
        face_cents=10000,
        issued_on="2026-01-01",
        expires_on="2026-12-31",
    )
    act(redeem_voucher, db, gift.id, redeemed_on="2026-06-01", amount_cents=4000)
    breakage = voucher_breakage(db, as_of="2027-01-15")
    assert breakage["expired_balance_cents"] == 6000
    assert breakage["breakage_bp"] == 6000


def test_insurance_and_literary_analytics(db: sqlite3.Connection) -> None:
    policy = act(
        create_policy,
        db,
        code="INS-AN",
        insurer="StageCover",
        kind="property",
        cover_cents=1_000_000,
        premium_cents=20_000,
        starts_on="2027-01-01",
        ends_on="2027-12-31",
    )
    act(
        open_claim,
        db,
        policy.id,
        claimed_on="2027-06-10",
        incident_on="2027-06-01",
        amount_cents=50_000,
    )
    exposure = insurance_exposure(db, as_of="2027-07-01")
    assert exposure[0]["kind"] == "property"
    assert exposure[0]["open_claim_cents"] == 50_000
    play = act(
        log_submission,
        db,
        code="SUB-AN",
        title="Analytics Play",
        writer="Jo",
        submitted_on="2027-01-20",
    )
    act(add_report, db, play.id, reader="Sam", reported_on="2027-02-01", score=70)
    pipeline = literary_pipeline(db)
    assert pipeline[0]["status"] == "reading"
    assert pipeline[0]["mean_score"] == 70
    assert pipeline[0]["share_bp"] == 10000


def test_workshop_storage_key_sponsor_analytics(db: sqlite3.Connection) -> None:
    workshop = act(
        create_workshop,
        db,
        code="WS-AN",
        title="Analytics Workshop",
        session_on="2027-04-10",
        starts_at="10:00",
        ends_at="12:00",
        capacity=10,
    )
    act(enrol, db, workshop.id, name="Kim", places=5, paid_cents=5000)
    fill = workshop_fill(db, since="2027-04-01", until="2027-04-30")
    assert fill[0]["fill_bp"] == 5000
    unit = act(create_unit, db, code="STORE-AN", name="Analytics Unit", capacity_items=20)
    act(store_item, db, unit.id, label="Flats", quantity=5, stored_on="2027-04-01")
    pressure = storage_pressure(db)
    assert pressure[0]["used_bp"] == 2500
    key = act(create_key, db, code="KEY-AN", label="Stage door", copies=2)
    act(issue_key, db, key.id, holder="Sam", issued_on="2027-03-01", due_on="2027-03-05")
    risk = key_risk(db, as_of="2027-03-20")
    assert risk["copies"] == 2
    assert risk["overdue"] == 1
    assert risk["out_bp"] == 5000
    sponsor = act(create_sponsor, db, code="SP-AN", name="Analytics Bank", pledged_cents=100_000)
    act(promise_benefit, db, sponsor.id, benefit="Credit", due_on="2027-05-01")
    pipeline = sponsor_pipeline(db)
    assert pipeline[0]["promised_benefits"] == 1


def test_vehicle_fleet_and_media_risk(db: sqlite3.Connection) -> None:
    van = act(
        create_vehicle,
        db,
        code="VAN-AN",
        label="Analytics van",
        insured_until="2027-01-01",
    )
    trip = act(
        book_vehicle,
        db,
        van.id,
        starts_on="2026-12-20",
        ends_on="2026-12-21",
        odometer_start=5000,
    )
    act(set_booking_status, db, trip.id, status="out")
    act(set_booking_status, db, trip.id, status="returned", odometer_end=5300)
    fleet = vehicle_fleet(db, as_of="2027-02-01")
    assert fleet[0]["kind"] == "van"
    assert fleet[0]["distance_km"] == 300
    assert fleet[0]["insurance_lapsed"] == 1
    act(
        create_asset,
        db,
        code="IMG-AN",
        title="Analytics still",
        captured_on="2026-06-01",
        rights_until="2027-01-15",
    )
    risk = media_rights_risk(db, as_of="2027-02-01")
    assert risk["assets"] == 1
    assert risk["lapsed"] == 1
    assert risk["lapsed_bp"] == 10000
