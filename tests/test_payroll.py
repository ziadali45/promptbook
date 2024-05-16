"""Payroll runs and payslip lines."""

from __future__ import annotations

import sqlite3

from conftest import act, make_person, raises_code
from promptbook.payroll import add_line, create_run, list_lines, list_runs, set_run_status


def test_create_run_and_empty_approval_guard(db: sqlite3.Connection) -> None:
    march = act(
        create_run,
        db,
        code="PAY-2027-03",
        period_start="2027-03-01",
        period_end="2027-03-31",
    )
    assert march.status == "draft"
    assert march.period_end == "2027-03-31"
    with raises_code("payroll_period_invalid"):
        act(
            create_run,
            db,
            code="PAY-BAD",
            period_start="2027-04-30",
            period_end="2027-04-01",
        )
    act(set_run_status, db, march.id, status="calculated")
    with raises_code("payroll_run_empty"):
        act(set_run_status, db, march.id, status="approved")
    assert [run.code for run in list_runs(db).items] == ["PAY-2027-03"]


def test_add_line_derives_net_and_locks_after_approval(db: sqlite3.Connection) -> None:
    ada = make_person(db)
    april = act(
        create_run,
        db,
        code="PAY-2027-04",
        period_start="2027-04-01",
        period_end="2027-04-30",
    )
    line = act(add_line, db, april.id, ada.id, gross_cents=300000, deductions_cents=45000)
    assert line.net_cents == 255000
    assert line.status == "pending"
    with raises_code("payroll_deductions_exceed"):
        act(add_line, db, april.id, ada.id, gross_cents=1000, deductions_cents=2000)
    act(set_run_status, db, april.id, status="calculated")
    act(set_run_status, db, april.id, status="approved")
    with raises_code("payroll_run_locked"):
        act(add_line, db, april.id, ada.id, gross_cents=1000)
    assert [row.id for row in list_lines(db, april.id).items] == [line.id]
