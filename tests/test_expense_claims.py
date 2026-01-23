"""Expense claims: submission, decision, queue."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_person, refuses

from promptbook.expense_claims import (
    decide_expense_claim,
    expense_claim_queue,
    submit_expense_claim,
)
from promptbook.productions import Production


def test_claim_lifecycle(db: sqlite3.Connection, show: Production) -> None:
    person = make_person(db)
    claim = act(
        submit_expense_claim,
        db,
        person.id,
        submitted_on="2027-02-20",
        amount_cents="42.50",
        production_id=show.id,
        category="Travel",
        receipt_ref="T-9",
    )
    assert claim.amount_cents == 4250
    queue = expense_claim_queue(db, as_of="2027-02-21")
    assert queue["submitted"] == 1
    assert queue["submitted_cents"] == 4250
    refuses(
        "expense_claim_transition",
        decide_expense_claim,
        db,
        claim.id,
        decided_on="2027-02-21",
        outcome="paid",
    )
    approved = act(
        decide_expense_claim,
        db,
        claim.id,
        decided_on="2027-02-21",
        outcome="approved",
    )
    assert approved.status == "approved"
    paid = act(decide_expense_claim, db, claim.id, decided_on="2027-02-22", outcome="paid")
    assert paid.status == "paid"
    assert expense_claim_queue(db, as_of="2027-02-23")["submitted"] == 0
