"""Budget reports: variance and totals per production.

Split from ``budgets`` so line-editing guards and the
read-only variance arithmetic evolve separately.
"""

from __future__ import annotations

from typing import Any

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
    rows = budget_variance(conn, production_id)
    totals: dict[str, Any] = {"production_id": production_id, "categories": len(rows)}
    for field in ("planned_cents", "committed_cents", "actual_cents", "variance_cents"):
        totals[field] = sum(int(row[field]) for row in rows)
    return totals
