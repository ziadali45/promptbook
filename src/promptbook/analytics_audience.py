"""Audience analytics: patrons, memberships, surveys, access."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import as_of_date, share_bp, window
from promptbook.store import Conn, query_dicts


def membership_by_tier(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Active memberships and fee income per tier on a date."""
    day = as_of_date(as_of)
    rows = query_dicts(
        conn,
        """
        SELECT tier, COUNT(*) AS members,
               SUM(fee_cents) AS fees_cents,
               SUM(CASE WHEN ends_on <= date(?, '+30 days')
                        THEN 1 ELSE 0 END) AS expiring_soon
        FROM memberships
        WHERE status = 'active' AND starts_on <= ? AND ends_on >= ?
        GROUP BY tier ORDER BY members DESC, tier
        """,
        (day, day, day),
    )
    total = sum(int(row["members"]) for row in rows)
    for row in rows:
        row["member_share_bp"] = share_bp(int(row["members"]), total)
    return rows


def survey_by_production(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Survey volume, mean rating, and recommendation share per show."""
    start, end = window(since, until)
    rows = query_dicts(
        conn,
        """
        SELECT p.id AS production_id, p.title, COUNT(s.id) AS responses,
               COALESCE(ROUND(AVG(s.rating) * 100), 0) AS rating_x100,
               COALESCE(SUM(s.recommend), 0) AS recommends,
               COALESCE(SUM(s.rating >= 4), 0) AS delighted
        FROM productions p JOIN surveys s ON s.production_id = p.id
        WHERE s.submitted_on BETWEEN ? AND ?
        GROUP BY p.id, p.title ORDER BY responses DESC, p.title
        """,
        (start, end),
    )
    for row in rows:
        row["recommend_bp"] = share_bp(int(row["recommends"]), int(row["responses"]))
    return rows


def access_by_kind(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Access booking demand per kind across performances in a window."""
    start, end = window(since, until)
    rows = query_dicts(
        conn,
        """
        SELECT a.kind, COUNT(*) AS bookings, SUM(a.seats) AS seats,
               SUM(a.companion_seats) AS companion_seats,
               SUM(a.status = 'confirmed') AS confirmed,
               SUM(a.status = 'requested') AS awaiting
        FROM access_bookings a
        JOIN performances perf ON perf.id = a.performance_id
        WHERE perf.performance_on BETWEEN ? AND ?
          AND a.status != 'cancelled'
        GROUP BY a.kind ORDER BY seats DESC, a.kind
        """,
        (start, end),
    )
    total = sum(int(row["seats"]) for row in rows)
    for row in rows:
        row["seat_share_bp"] = share_bp(int(row["seats"]), total)
    return rows
