"""Invoice payment plans: instalments against an invoice.

The instalment is the outstanding balance divided evenly,
rounding up so the plan never under-collects; paying the
final instalment completes the plan.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.invoices import get_invoice
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date

PLAN_STATUSES = ("active", "complete", "defaulted")


@dataclass(frozen=True)
class PaymentPlan(TimestampedRecord):
    invoice_id: int
    instalments: int
    instalment_cents: int
    first_due_on: str
    paid_instalments: int
    status: str
    notes: str


_PLANS = Family("invoice_payment_plans", PaymentPlan, "payment_plan")
get_payment_plan = _PLANS.get
list_payment_plans = _PLANS.child_lister(
    get_invoice, "invoice_id", "first_due_on", status_choices=PLAN_STATUSES
)


def create_payment_plan(
    conn: Conn,
    invoice_id: int,
    *,
    actor: str,
    instalments: int,
    first_due_on: str,
    now: Stamp = None,
) -> PaymentPlan:
    """Split an invoice's outstanding balance into instalments."""
    invoice = get_invoice(conn, invoice_id)
    if instalments < 2 or instalments > 24:
        raise validation("plan_instalments", "instalments must be 2..24")
    if invoice.outstanding_cents <= 0:
        raise conflict("plan_settled", "invoice has nothing outstanding")
    active = query_dicts(
        conn,
        "SELECT id FROM invoice_payment_plans WHERE invoice_id = ?"
        " AND status = 'active'",
        (invoice.id,),
    )
    if active:
        raise conflict("plan_active", "invoice already has an active plan")
    instalment = -(-invoice.outstanding_cents // instalments)
    return _PLANS.create(
        conn,
        {
            "invoice_id": invoice.id,
            "instalments": instalments,
            "instalment_cents": instalment,
            "first_due_on": parse_date("first_due_on", first_due_on).isoformat(),
            "status": "active",
        },
        actor,
        now,
    )


def pay_instalment(
    conn: Conn, plan_id: int, *, actor: str, now: Stamp = None
) -> PaymentPlan:
    """Record one instalment paid against a plan."""
    plan = get_payment_plan(conn, plan_id)
    if plan.status != "active":
        raise conflict("plan_not_active", "payment plan is not active")
    paid = plan.paid_instalments + 1
    return _PLANS.update(
        conn,
        plan_id,
        {
            "paid_instalments": paid,
            "status": "complete" if paid >= plan.instalments else "active",
        },
        actor,
        now,
    )


def payment_plan_summary(conn: Conn) -> dict[str, Any]:
    """Instalment collection across all payment plans."""
    plan_rows = query_dicts(
        conn,
        "SELECT instalments, instalment_cents, paid_instalments, status"
        " FROM invoice_payment_plans",
        (),
    )
    due = sum(
        int(row["instalments"]) * int(row["instalment_cents"])
        for row in plan_rows
        if row["status"] != "defaulted"
    )
    collected = sum(
        int(row["paid_instalments"]) * int(row["instalment_cents"])
        for row in plan_rows
    )
    return {
        "plans": len(plan_rows),
        "active": sum(1 for row in plan_rows if row["status"] == "active"),
        "complete": sum(1 for row in plan_rows if row["status"] == "complete"),
        "scheduled_cents": due,
        "collected_cents": collected,
        "collected_bp": share_bp(collected, due),
    }
