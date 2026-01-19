"""Expense claims: staff spending awaiting a decision.

A claim is submitted with its receipt, then approved,
rejected, or paid. Ageing submitted claims are the
queue finance clears before payroll.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person

STATUSES = ("submitted", "approved", "rejected", "paid")


@dataclass(frozen=True)
class ExpenseClaim(TimestampedRecord):
    person_id: int
    production_id: int | None
    submitted_on: str
    category: str
    amount_cents: int
    receipt_ref: str
    status: str
    decided_on: str | None
    notes: str


_CLAIMS = Family("expense_claims", ExpenseClaim, "expense_claim")
get_expense_claim = _CLAIMS.get
list_expense_claims = _CLAIMS.child_lister(
    get_person, "person_id", "submitted_on", status_choices=STATUSES
)
