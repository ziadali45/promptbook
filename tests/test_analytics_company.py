"""Company-operations analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import act, make_person, make_production
from promptbook.analytics_company import audition_funnel, payroll_cost_trend, voucher_breakage
from promptbook.auditions import book_auditionee, create_session, set_auditionee_status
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
