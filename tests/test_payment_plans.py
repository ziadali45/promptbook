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
