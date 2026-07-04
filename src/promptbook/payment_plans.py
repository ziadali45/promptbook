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
