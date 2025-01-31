"""Depth analytics: assets, privacy, gala, and commissions."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import window, with_share, with_total_share
from promptbook.store import Conn, query_dicts


def asset_book_by_production(conn: Conn) -> list[dict[str, Any]]:
    """Fixed-asset book value assigned to each production."""
    production_assets = query_dicts(
        conn,
        """
        SELECT COALESCE(p.code, 'unassigned') AS production_code,
               COALESCE(p.title, 'Unassigned') AS production_title,
               COUNT(a.id) AS assets,
               SUM(a.cost_cents) AS cost_cents,
               SUM(a.accumulated_cents) AS accumulated_cents,
               SUM(a.cost_cents - a.accumulated_cents) AS book_value_cents,
               SUM(a.status IN ('disposed', 'retired')) AS left_assets
        FROM fixed_assets a
        LEFT JOIN productions p ON p.id = a.production_id
        GROUP BY p.code, p.title
        ORDER BY book_value_cents DESC, production_code
        """,
    )
    return with_share(production_assets, "written_down_bp", "accumulated_cents", "cost_cents")


def depreciation_by_method(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Posted and reversed depreciation by method in a window."""
    depreciation_start, depreciation_end = window(since, until)
    method_rows = query_dicts(
        conn,
        """
        SELECT method, COUNT(*) AS entries,
               SUM(status = 'posted') AS posted_entries,
               SUM(status = 'reversed') AS reversed_entries,
               SUM(CASE WHEN status = 'posted'
                        THEN amount_cents ELSE 0 END) AS posted_cents,
               SUM(CASE WHEN status = 'reversed'
                        THEN amount_cents ELSE 0 END) AS reversed_cents
        FROM depreciation_entries
        WHERE period_on BETWEEN ? AND ?
        GROUP BY method
        ORDER BY posted_cents DESC, method
        """,
        (depreciation_start, depreciation_end),
    )
    return with_total_share(method_rows, "posted_share_bp", "posted_cents")
