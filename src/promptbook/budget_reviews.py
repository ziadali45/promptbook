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
    get_production, "production_id", "reviewed_on", status_choices=REVIEW_STATUSES
)


def review_production_budget(
    conn: Conn,
    production_id: int,
    *,
    actor: str,
    reviewed_on: str,
    reviewer: str,
    now: Stamp = None,
) -> BudgetReview:
    """Snapshot planned and actual budget totals for review."""
    production = get_production(conn, production_id)
    if not reviewer.strip():
        raise validation("review_reviewer", "reviewer is required")
    totals = query_dicts(
        conn,
        "SELECT planned_cents, actual_cents FROM budget_lines"
        " WHERE production_id = ?",
        (production.id,),
    )
    planned = sum(int(row["planned_cents"]) for row in totals)
    actual = sum(int(row["actual_cents"]) for row in totals)
    over_bp = share_bp(actual - planned, planned) if actual > planned else 0
    return _REVIEWS.create(
        conn,
        {
            "production_id": production.id,
            "reviewed_on": parse_date("reviewed_on", reviewed_on).isoformat(),
            "reviewer": reviewer.strip(),
            "planned_cents": planned,
            "actual_cents": actual,
            "status": "flagged" if over_bp > 1000 else "reviewed",
        },
        actor,
        now,
    )


def close_budget_review(
    conn: Conn, review_id: int, *, actor: str, now: Stamp = None
) -> BudgetReview:
    """Close a budget review once actions are agreed."""
    review = get_budget_review(conn, review_id)
    if review.status == "closed":
        raise conflict("review_closed", "budget review already closed")
    return _REVIEWS.update(conn, review_id, {"status": "closed"}, actor, now)


def budget_review_summary(conn: Conn, production_id: int) -> dict[str, Any]:
    """Latest review variance for a production."""
    review_rows = query_dicts(
        conn,
        "SELECT planned_cents, actual_cents, status"
        " FROM production_budget_reviews WHERE production_id = ?"
        " ORDER BY reviewed_on, id",
        (production_id,),
    )
    latest = review_rows[-1] if review_rows else None
    return {
        "production_id": production_id,
        "reviews": len(review_rows),
        "flagged": sum(1 for row in review_rows if row["status"] == "flagged"),
        "latest_planned_cents": int(latest["planned_cents"]) if latest else 0,
        "latest_actual_cents": int(latest["actual_cents"]) if latest else 0,
        "latest_variance_cents": (
            int(latest["actual_cents"]) - int(latest["planned_cents"])
            if latest
            else 0
        ),
    }
