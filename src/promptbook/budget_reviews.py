"""Production budget reviews: planned against actual, dated.

A review freezes the budget totals on the day it happens
so later spending cannot rewrite what the producer saw;
variance beyond ten percent flags the review for action.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date

REVIEW_STATUSES = ("reviewed", "flagged", "closed")


@dataclass(frozen=True)
class BudgetReview(TimestampedRecord):
    production_id: int
    reviewed_on: str
    reviewer: str
    planned_cents: int
    actual_cents: int
    status: str
    notes: str


_REVIEWS = Family("production_budget_reviews", BudgetReview, "budget_review")
get_budget_review = _REVIEWS.get
list_budget_reviews = _REVIEWS.child_lister(
