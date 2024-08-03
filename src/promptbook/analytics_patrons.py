"""Patron analytics: deposits, recommendations, kinds, ushers."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import as_of_date, share_bp, window, with_share
from promptbook.store import Conn, query_dicts


def group_deposit_exposure(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Held group seats and deposits for upcoming performances."""
    holds = query_dicts(
        conn,
        """
        SELECT g.status, COUNT(*) AS bookings,
               COALESCE(SUM(g.seats), 0) AS seats,
               COALESCE(SUM(g.deposit_cents), 0) AS deposits_cents,
               MIN(p.performance_on) AS next_performance
        FROM group_bookings g
        JOIN performances p ON p.id = g.performance_id
        WHERE g.status IN ('held', 'confirmed')
          AND p.performance_on >= ?
        GROUP BY g.status ORDER BY g.status
        """,
        (as_of_date(as_of),),
    )
    total_seats = sum(int(hold["seats"]) for hold in holds)
    for hold in holds:
        hold["seat_share_bp"] = share_bp(int(hold["seats"]), total_seats)
    return holds


def survey_recommend_share(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Recommend intent and average rating per production."""
    verdicts = query_dicts(
        conn,
        """
        SELECT p.title, COUNT(*) AS responses,
               SUM(s.recommend = 1) AS recommenders,
               CAST(AVG(s.rating) * 100 AS INTEGER) AS rating_x100
        FROM surveys s
        JOIN productions p ON p.id = s.production_id
        WHERE s.submitted_on BETWEEN ? AND ?
        GROUP BY p.id, p.title ORDER BY responses DESC, p.title
        """,
        window(since, until),
    )
    return with_share(verdicts, "recommend_bp", "recommenders", "responses")
