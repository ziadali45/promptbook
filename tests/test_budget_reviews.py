"""Budget reviews: snapshots, flagging, closure."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, refuses

from promptbook.budget_reviews import (
    budget_review_summary,
    close_budget_review,
    review_production_budget,
)
from promptbook.budgets import create_line
from promptbook.productions import Production


def test_budget_review_summary(db: sqlite3.Connection, show: Production) -> None:
    act(
        create_line,
        db,
        show.id,
        category="set",
        planned_cents="100.00",
        actual_cents="130.00",
    )
    act(
        create_line,
        db,
        show.id,
        category="cast",
        planned_cents="300.00",
        actual_cents="320.00",
    )
    refuses(
        "review_reviewer",
        review_production_budget,
        db,
        show.id,
        reviewed_on="2027-03-10",
        reviewer="",
    )
    review = act(
        review_production_budget,
        db,
        show.id,
        reviewed_on="2027-03-10",
        reviewer="producer",
    )
    assert review.planned_cents == 40000
    assert review.actual_cents == 45000
    assert review.status == "flagged"
    act(close_budget_review, db, review.id)
    refuses("review_closed", close_budget_review, db, review.id)
    summary = budget_review_summary(db, show.id)
    assert summary["reviews"] == 1
    assert summary["latest_variance_cents"] == 5000
