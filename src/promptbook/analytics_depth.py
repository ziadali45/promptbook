"""Depth analytics: assets, privacy, gala, and commissions."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import as_of_date, window, with_share, with_total_share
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


def privacy_ageing(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Open privacy requests by kind, overdue and unverified exposed."""
    privacy_day = as_of_date(as_of)
    privacy_kinds = query_dicts(
        conn,
        """
        SELECT kind, COUNT(*) AS requests,
               SUM(status = 'received') AS received,
               SUM(status = 'in_progress') AS in_progress,
               SUM(identity_verified = 0) AS unverified,
               SUM(due_on < ?) AS overdue,
               MIN(due_on) AS earliest_due
        FROM privacy_requests
        WHERE status IN ('received', 'in_progress')
        GROUP BY kind
        ORDER BY overdue DESC, earliest_due, kind
        """,
        (privacy_day,),
    )
    return with_share(privacy_kinds, "overdue_bp", "overdue", "requests")


def gala_donor_concentration(conn: Conn) -> list[dict[str, Any]]:
    """Auction value concentration by donor across gala events."""
    gala_donors = query_dicts(
        conn,
        """
        SELECT donor, COUNT(*) AS lots,
               SUM(status = 'sold') AS sold_lots,
               SUM(status = 'unsold') AS unsold_lots,
               SUM(reserve_cents) AS reserve_cents,
               SUM(CASE WHEN status = 'sold'
                        THEN winning_bid_cents ELSE 0 END) AS winning_cents,
               COUNT(DISTINCT event_id) AS events
        FROM auction_lots
        WHERE status != 'withdrawn'
        GROUP BY donor
        ORDER BY winning_cents DESC, reserve_cents DESC, donor
        """,
    )
    return with_total_share(gala_donors, "winning_share_bp", "winning_cents")
