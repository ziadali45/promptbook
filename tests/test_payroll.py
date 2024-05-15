"""Payroll runs and payslip lines."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.payroll import create_run, list_runs, set_run_status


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
