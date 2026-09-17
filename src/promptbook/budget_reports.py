"""Budget reports: variance and totals per production.

Split from ``budgets`` so line-editing guards and the
read-only variance arithmetic evolve separately.
"""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.productions import get_production
from promptbook.store import Conn, query_dicts


def budget_variance(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Planned vs committed vs actual per category, in cents.

    Variance is planned minus actual: positive means money
    remains, negative means the category overspent. The
    committed-but-unspent remainder is reported separately
    so a category can look underspent while already owing.
    """
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT category, COUNT(*) AS lines,
               SUM(planned_cents) AS planned_cents,
               SUM(committed_cents) AS committed_cents,
               SUM(actual_cents) AS actual_cents,
               SUM(planned_cents) - SUM(actual_cents) AS variance_cents,
               SUM(committed_cents) - SUM(actual_cents) AS owing_cents
        FROM budget_lines
        WHERE production_id = ? AND status != 'closed'
        GROUP BY category
        ORDER BY category
        """,
        (production_id,),
    )


def budget_totals(conn: Conn, production_id: int) -> dict[str, Any]:
    budget_rows = budget_variance(conn, production_id)
    totals: dict[str, Any] = {"production_id": production_id, "categories": len(budget_rows)}
    for field in ("planned_cents", "committed_cents", "actual_cents", "variance_cents"):
        totals[field] = sum(int(row[field]) for row in budget_rows)
    return totals


def budget_burn_by_production(conn: Conn) -> list[dict[str, Any]]:
    """Planned, committed, and actual budget burn per production."""
    burns = query_dicts(
        conn,
        """
        SELECT p.id AS production_id, p.title,
               COALESCE(SUM(b.planned_cents), 0) AS planned_cents,
               COALESCE(SUM(b.committed_cents), 0) AS committed_cents,
               COALESCE(SUM(b.actual_cents), 0) AS actual_cents,
               COUNT(b.id) AS budget_lines
        FROM productions p
        LEFT JOIN budget_lines b ON b.production_id = p.id
        WHERE p.active = 1 AND p.status != 'closed'
        GROUP BY p.id, p.title ORDER BY actual_cents DESC, p.title
        """,
    )
    for burn in burns:
        burn["burn_bp"] = share_bp(int(burn["actual_cents"]), int(burn["planned_cents"]))
        burn["remaining_cents"] = int(burn["planned_cents"]) - int(burn["actual_cents"])
    return burns


def overspend_lines(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Budget lines whose actuals already exceed the plan.

    Only live lines count: a closed line's overspend is
    history, while an approved or draft line over plan is
    still a decision somebody has to fund or cut.
    """
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT id AS budget_line_id, category, description,
               planned_cents, committed_cents, actual_cents,
               actual_cents - planned_cents AS overspend_cents,
               status
        FROM budget_lines
        WHERE production_id = ? AND status != 'closed'
          AND actual_cents > planned_cents
        ORDER BY overspend_cents DESC, category
        """,
        (production_id,),
    )


def category_share(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Each category's share of the planned budget, in bp."""
    budget_rows = budget_variance(conn, production_id)
    planned_total = sum(int(row["planned_cents"]) for row in budget_rows)
    for row in budget_rows:
        planned = int(row["planned_cents"])
        row["share_bp"] = share_bp(planned, planned_total)
    return budget_rows


def forecast_at_completion(conn: Conn, production_id: int) -> dict[str, Any]:
    """Expected final spend: actuals plus unspent commitments.

    A line forecast is the greater of actual and committed,
    because committed money is already owed even where the
    invoice has not landed; planned-but-uncommitted money
    is reported as headroom, not assumed spent.
    """
    get_production(conn, production_id)
    row = conn.execute(
        """
        SELECT COALESCE(SUM(planned_cents), 0) AS planned_cents,
               COALESCE(SUM(MAX(actual_cents, committed_cents)), 0)
                   AS forecast_cents,
               COALESCE(SUM(actual_cents), 0) AS actual_cents,
               COALESCE(SUM(committed_cents), 0) AS committed_cents
        FROM budget_lines
        WHERE production_id = ? AND status != 'closed'
        """,
        (production_id,),
    ).fetchone()
    planned, forecast = int(row[0]), int(row[1])
    return {
        "production_id": production_id,
        "planned_cents": planned,
        "forecast_cents": forecast,
        "actual_cents": int(row[2]),
        "committed_cents": int(row[3]),
        "headroom_cents": planned - forecast,
        "over_plan": forecast > planned,
    }


def contingency_status(
    conn: Conn, production_id: int, *, contingency_bp: int = 1000
) -> dict[str, Any]:
    """Forecast spend against plan plus contingency allowance.

    Contingency is a slice of the planned total held for
    the unknown; this reports whether forecast spend has
    started eating it, and by how much.
    """
    forecast = forecast_at_completion(conn, production_id)
    planned = int(forecast["planned_cents"])
    allowance = planned * contingency_bp // 10000
    forecast_cents = int(forecast["forecast_cents"])
    return {
        "production_id": production_id,
        "planned_cents": planned,
        "contingency_bp": contingency_bp,
        "contingency_cents": allowance,
        "forecast_cents": forecast_cents,
        "contingency_used_cents": max(forecast_cents - planned, 0),
        "within_contingency": forecast_cents <= planned + allowance,
    }


def draft_lines_awaiting(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Draft budget lines still awaiting approval, largest first."""
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT id AS budget_line_id, category, description,
               planned_cents, committed_cents, actual_cents, updated_at
        FROM budget_lines
        WHERE production_id = ? AND status = 'draft'
        ORDER BY planned_cents DESC, category
        """,
        (production_id,),
    )


def category_forecast(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Forecast final spend per budget category."""
    get_production(conn, production_id)
    forecast_rows = query_dicts(
        conn,
        """
        SELECT category,
               SUM(planned_cents) AS planned_cents,
               SUM(MAX(actual_cents, committed_cents)) AS forecast_cents,
               SUM(actual_cents) AS actual_cents
        FROM budget_lines
        WHERE production_id = ? AND status != 'closed'
        GROUP BY category
        ORDER BY category
        """,
        (production_id,),
    )
    for category_row in forecast_rows:
        category_row["headroom_cents"] = int(category_row["planned_cents"]) - int(
            category_row["forecast_cents"]
        )
    return forecast_rows


def approval_coverage(conn: Conn, production_id: int) -> dict[str, Any]:
    """Planned money by approval status for a production.

    A budget that is mostly draft a week before opening
    is not a budget; coverage by value, not line count,
    is what the producer needs to chase.
    """
    get_production(conn, production_id)
    budget_rows = query_dicts(
        conn,
        """
        SELECT status, COUNT(*) AS lines, SUM(planned_cents) AS planned_cents
        FROM budget_lines
        WHERE production_id = ?
        GROUP BY status
        """,
        (production_id,),
    )
    by_status = {
        str(row["status"]): {
            "lines": int(row["lines"]),
            "planned_cents": int(row["planned_cents"]),
        }
        for row in budget_rows
    }
    total = sum(entry["planned_cents"] for entry in by_status.values())
    approved = sum(
        entry["planned_cents"]
        for status, entry in by_status.items()
        if status in ("approved", "frozen")
    )
    return {
        "production_id": production_id,
        "by_status": by_status,
        "planned_cents": total,
        "approved_cents": approved,
        "approved_bp": share_bp(approved, total),
    }


def category_concentration(conn: Conn, production_id: int) -> dict[str, Any]:
    """How much of the plan sits in the largest category.

    A budget dominated by one category is a single
    negotiation away from trouble; concentration makes
    that exposure a number instead of a feeling.
    """
    get_production(conn, production_id)
    budget_rows = query_dicts(
        conn,
        """
        SELECT category, SUM(planned_cents) AS planned_cents
        FROM budget_lines WHERE production_id = ?
        GROUP BY category ORDER BY planned_cents DESC, category
        """,
        (production_id,),
    )
    planned_total = sum(int(row["planned_cents"]) for row in budget_rows)
    largest_category = str(budget_rows[0]["category"]) if budget_rows else None
    largest_cents = int(budget_rows[0]["planned_cents"]) if budget_rows else 0
    top_three = sum(int(row["planned_cents"]) for row in budget_rows[:3])
    return {
        "production_id": production_id,
        "categories": len(budget_rows),
        "planned_cents": planned_total,
        "largest_category": largest_category,
        "largest_share_bp": share_bp(largest_cents, planned_total),
        "top_three_share_bp": share_bp(top_three, planned_total),
        "concentrated": share_bp(largest_cents, planned_total) >= 5000,
    }
