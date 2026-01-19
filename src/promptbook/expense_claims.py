"""Expense claims: staff spending awaiting a decision.

A claim is submitted with its receipt, then approved,
rejected, or paid. Ageing submitted claims are the
queue finance clears before payroll.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp
from promptbook.timeutil import parse_date
from promptbook.validation import clean_value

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

_MONEY = ("money_cents", (1, 2_000_000_000, True))


def submit_expense_claim(
    conn: Conn,
    person_id: int,
    *,
    actor: str,
    submitted_on: str,
    amount_cents: Any,
    production_id: int | None = None,
    category: str = "general",
    receipt_ref: str = "",
    now: Stamp = None,
) -> ExpenseClaim:
    """Submit one expense claim for a person."""
    get_person(conn, person_id)
    if production_id is not None:
        get_production(conn, production_id)
    if not category.strip():
        raise validation("expense_category", "category must not be empty")
    return _CLAIMS.create(
        conn,
        {
            "person_id": person_id,
            "production_id": production_id,
            "submitted_on": parse_date("submitted_on", submitted_on).isoformat(),
            "category": category.strip().lower(),
            "amount_cents": int(clean_value("amount_cents", amount_cents, _MONEY)),
            "receipt_ref": receipt_ref.strip(),
            "status": "submitted",
            "decided_on": None,
            "notes": "",
        },
        actor,
        now,
    )


def decide_expense_claim(
    conn: Conn,
    claim_id: int,
    *,
    actor: str,
    decided_on: str,
    outcome: str,
    now: Stamp = None,
) -> ExpenseClaim:
    """Approve, reject, or pay a submitted claim.

    Payment follows approval in the same register so
    the queue never loses a claim between decisions.
    """
    claim = get_expense_claim(conn, claim_id)
    allowed = {
        "submitted": ("approved", "rejected"),
        "approved": ("paid",),
    }
    if outcome not in allowed.get(claim.status, ()):
        raise conflict("expense_claim_transition", "claim cannot move to that outcome")
    return _CLAIMS.update(
        conn,
        claim_id,
        {
            "status": outcome,
            "decided_on": parse_date("decided_on", decided_on).isoformat(),
        },
        actor,
        now,
    )
