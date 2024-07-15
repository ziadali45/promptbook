"""Company-operations analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import act, make_person, make_production
from promptbook.analytics_company import (
    audition_funnel,
    insurance_exposure,
    literary_pipeline,
    payroll_cost_trend,
    voucher_breakage,
)
from promptbook.auditions import book_auditionee, create_session, set_auditionee_status
from promptbook.insurance import create_policy, open_claim
from promptbook.literary import add_report, log_submission
from promptbook.payroll import add_line, create_run
from promptbook.vouchers import issue_voucher, redeem_voucher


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
