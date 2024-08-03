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


def patron_kind_mix(conn: Conn) -> list[dict[str, Any]]:
    """Active patrons by kind, with contactable share per kind."""
    kinds = query_dicts(
        conn,
        """
        SELECT kind, COUNT(*) AS patrons,
               SUM(consent_email = 1) AS email_consented,
               SUM(consent_post = 1) AS post_consented,
               SUM(email != '') AS with_email
        FROM patrons WHERE active = 1
        GROUP BY kind ORDER BY patrons DESC, kind
        """,
    )
    return with_share(kinds, "email_consent_bp", "email_consented", "patrons")


def usher_no_show_rate(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Front-of-house reliability: no-shows against worked shifts."""
    reliability = query_dicts(
        conn,
        """
        SELECT pe.name,
               SUM(u.status = 'worked') AS worked,
               SUM(u.status = 'no_show') AS no_shows,
               COUNT(*) AS shifts
        FROM usher_shifts u
        JOIN performances pf ON pf.id = u.performance_id
        JOIN people pe ON pe.id = u.person_id
        WHERE pf.performance_on BETWEEN ? AND ?
          AND u.status IN ('worked', 'no_show')
        GROUP BY pe.id, pe.name
        HAVING no_shows > 0
        ORDER BY no_shows DESC, pe.name
        """,
        window(since, until),
    )
    return with_share(reliability, "no_show_bp", "no_shows", "shifts")
