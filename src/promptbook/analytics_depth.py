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


def commission_exposure(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Open commission fees and delivery risk by writer."""
    commission_day = as_of_date(as_of)
    writer_commissions = query_dicts(
        conn,
        """
        SELECT writer, COUNT(*) AS commissions,
               SUM(status IN ('briefed', 'drafting')) AS undelivered,
               SUM(delivery_due_on < ?
                   AND status IN ('briefed', 'drafting')) AS overdue,
               SUM(fee_cents) AS fee_cents,
               SUM(paid_cents) AS paid_cents,
               SUM(fee_cents - paid_cents) AS outstanding_cents,
               MIN(delivery_due_on) AS earliest_delivery
        FROM commissions
        WHERE status != 'abandoned'
        GROUP BY writer
        ORDER BY overdue DESC, outstanding_cents DESC, writer
        """,
        (commission_day,),
    )
    return with_share(writer_commissions, "paid_bp", "paid_cents", "fee_cents")


def seat_hold_conversion(conn: Conn) -> list[dict[str, Any]]:
    """Seat holds by section, confirmed against released or expired."""
    section_holds = query_dicts(
        conn,
        """
        SELECT s.code AS section_code, s.name AS section_name,
               s.capacity, COUNT(h.id) AS holds,
               COALESCE(SUM(h.seats), 0) AS held_seats,
               COALESCE(SUM(CASE WHEN h.status = 'confirmed'
                                 THEN h.seats ELSE 0 END), 0)
                   AS confirmed_seats,
               COALESCE(SUM(CASE WHEN h.status IN ('released', 'expired')
                                 THEN h.seats ELSE 0 END), 0)
                   AS lapsed_seats
        FROM seat_sections s
        LEFT JOIN seat_holds h ON h.section_id = s.id
        WHERE s.active = 1
        GROUP BY s.id, s.code, s.name, s.capacity
        ORDER BY confirmed_seats DESC, s.code
        """,
    )
    return with_share(section_holds, "conversion_bp", "confirmed_seats", "held_seats")
