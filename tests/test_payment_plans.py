"""Payment plans: instalment split and collection."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, refuses

from promptbook.invoices import create_invoice
from promptbook.payment_plans import (
    create_payment_plan,
    pay_instalment,
    payment_plan_summary,
)


def test_payment_plan_summary(db: sqlite3.Connection) -> None:
    hire = act(
        create_invoice,
        db,
        code="INV-PLAN",
        customer="School",
        issued_on="2027-03-01",
        due_on="2027-03-31",
        amount_cents="1000.00",
    )
    refuses(
        "plan_instalments",
        create_payment_plan,
        db,
        hire.id,
        instalments=1,
        first_due_on="2027-04-01",
    )
    plan = act(
        create_payment_plan,
        db,
        hire.id,
        instalments=4,
        first_due_on="2027-04-01",
    )
    assert plan.instalment_cents == 25000
    refuses(
        "plan_active",
        create_payment_plan,
        db,
        hire.id,
        instalments=2,
        first_due_on="2027-04-01",
    )
    act(pay_instalment, db, plan.id)
    act(pay_instalment, db, plan.id)
    summary = payment_plan_summary(db)
    assert summary["active"] == 1
    assert summary["scheduled_cents"] == 100000
    assert summary["collected_cents"] == 50000
    assert summary["collected_bp"] == 5000
    act(pay_instalment, db, plan.id)
    done = act(pay_instalment, db, plan.id)
    assert done.status == "complete"
    refuses("plan_not_active", pay_instalment, db, plan.id)
