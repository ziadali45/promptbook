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
from promptbook.store import Conn, Stamp, query_dicts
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


def expense_claim_queue(conn: Conn, *, as_of: str) -> dict[str, Any]:
    """Submitted and approved claims awaiting money movement."""
    cutoff = parse_date("as_of", as_of).isoformat()
    expense_rows = query_dicts(
        conn,
        """
        SELECT status, amount_cents, submitted_on, receipt_ref
        FROM expense_claims
        WHERE status IN ('submitted', 'approved')
        """,
    )
    submitted = [row for row in expense_rows if row["status"] == "submitted"]
    approved = [row for row in expense_rows if row["status"] == "approved"]
    return {
        "as_of": cutoff,
        "submitted": len(submitted),
        "submitted_cents": sum(int(row["amount_cents"]) for row in submitted),
        "approved_unpaid": len(approved),
        "approved_unpaid_cents": sum(int(row["amount_cents"]) for row in approved),
        "unreceipted": sum(1 for row in expense_rows if not str(row["receipt_ref"]).strip()),
        "oldest_submitted_on": min((str(row["submitted_on"]) for row in submitted), default=""),
    }


def expense_claims_by_category(conn: Conn) -> list[dict[str, Any]]:
    """Claim volume and paid share grouped by category.

    Category concentration shows where receipt discipline
    and approval limits actually matter.
    """
    expense_rows = query_dicts(
        conn,
        """
        SELECT category, COUNT(*) AS claims,
               SUM(amount_cents) AS claimed_cents,
               SUM(CASE WHEN status = 'paid' THEN amount_cents ELSE 0 END)
                   AS paid_cents,
               SUM(CASE WHEN status = 'rejected' THEN 1 ELSE 0 END)
                   AS rejected_claims
        FROM expense_claims
        GROUP BY category
        ORDER BY claimed_cents DESC, category
        """,
    )
    for row in expense_rows:
        claimed = int(row["claimed_cents"] or 0)
        row["paid_bp"] = int(int(row["paid_cents"] or 0) * 10000 / claimed) if claimed else 0
    return expense_rows
