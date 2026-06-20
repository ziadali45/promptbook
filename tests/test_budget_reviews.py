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
