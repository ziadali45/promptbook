"""Audience analytics: patrons, memberships, surveys, access."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import (
    as_of_date,
    require_limit,
    share_bp,
    window,
    with_share,
    with_total_share,
)
from promptbook.errors import validation
from promptbook.store import Conn, query_dicts


def membership_by_tier(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Active memberships and fee income per tier on a date."""
    day = as_of_date(as_of)
    tiers = query_dicts(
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
    return with_total_share(tiers, "member_share_bp", "members")


def survey_by_production(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Survey volume, mean rating, and recommendation share per show."""
    surveys = query_dicts(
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
        window(since, until),
    )
    return with_share(surveys, "recommend_bp", "recommends", "responses")


def access_by_kind(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Access booking demand per kind across performances in a window."""
    access_kinds = query_dicts(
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
        window(since, until),
    )
    return with_total_share(access_kinds, "seat_share_bp", "seats")


def group_booking_pressure(
    conn: Conn, *, since: str, until: str, limit: int = 20
) -> list[dict[str, Any]]:
    """Group seats held against capacity for upcoming performances."""
    window_start, window_end = window(since, until)
    pressures = query_dicts(
        conn,
        """
        SELECT perf.id AS performance_id, perf.performance_on, p.title,
               perf.capacity,
               COALESCE(SUM(g.seats), 0) AS group_seats,
               COALESCE(SUM(g.deposit_cents), 0) AS deposits_cents,
               COUNT(g.id) AS groups
        FROM performances perf
        JOIN productions p ON p.id = perf.production_id
        LEFT JOIN group_bookings g
          ON g.performance_id = perf.id
         AND g.status IN ('held', 'confirmed')
        WHERE perf.performance_on BETWEEN ? AND ?
        GROUP BY perf.id, perf.performance_on, p.title, perf.capacity
        ORDER BY group_seats DESC, perf.performance_on LIMIT ?
        """,
        (window_start, window_end, require_limit(limit)),
    )
    return with_share(pressures, "group_share_bp", "group_seats", "capacity")


def patron_consent_mix(conn: Conn) -> list[dict[str, Any]]:
    """Consent reach per patron kind: email, post, both, neither."""
    mix = query_dicts(
        conn,
        """
        SELECT kind, COUNT(*) AS patrons,
               SUM(consent_email) AS email_consents,
               SUM(consent_post) AS post_consents,
               SUM(consent_email AND consent_post) AS both_channels,
               SUM(NOT consent_email AND NOT consent_post) AS no_consent
        FROM patrons WHERE active = 1
        GROUP BY kind ORDER BY patrons DESC, kind
        """,
    )
    for segment in mix:
        segment["email_bp"] = share_bp(int(segment["email_consents"]), int(segment["patrons"]))
    return mix


def mailing_list_health(conn: Conn) -> list[dict[str, Any]]:
    """Subscriber counts and churn share per mailing list."""
    health = query_dicts(
        conn,
        """
        SELECT m.code, m.name, m.active,
               COUNT(s.id) AS subscriptions,
               COALESCE(SUM(s.status = 'subscribed'), 0) AS subscribed,
               COALESCE(SUM(s.status = 'unsubscribed'), 0) AS unsubscribed
        FROM mailing_lists m
        LEFT JOIN list_subscriptions s ON s.list_id = m.id
        GROUP BY m.code, m.name, m.active
        ORDER BY subscribed DESC, m.code
        """,
    )
    for mailing in health:
        mailing["churn_bp"] = share_bp(int(mailing["unsubscribed"]), int(mailing["subscriptions"]))
    return health


def usher_coverage(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Front-of-house shift coverage per performance in a window."""
    start, end = window(since, until)
    coverage = query_dicts(
        conn,
        """
        SELECT perf.id AS performance_id, perf.performance_on, p.title,
               perf.capacity, COUNT(s.id) AS shifts,
               COALESCE(SUM(s.status = 'worked'), 0) AS worked,
               COALESCE(SUM(s.status = 'no_show'), 0) AS no_shows,
               COUNT(DISTINCT s.person_id) AS ushers
        FROM performances perf
        JOIN productions p ON p.id = perf.production_id
        LEFT JOIN usher_shifts s ON s.performance_id = perf.id
        WHERE perf.performance_on BETWEEN ? AND ?
        GROUP BY perf.id, perf.performance_on, p.title, perf.capacity
        ORDER BY perf.performance_on, p.title
        """,
        (start, end),
    )
    for show in coverage:
        seats = int(show["capacity"]) or 1
        show["seats_per_usher"] = seats // max(int(show["ushers"]), 1)
    return coverage


def lost_property_ageing(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Held lost property by age band and storage location."""
    day = as_of_date(as_of)
    ageing = query_dicts(
        conn,
        """
        SELECT location, COUNT(*) AS held,
               SUM(CAST(julianday(?) - julianday(found_on) AS INTEGER) >= 90)
                   AS over_90_days,
               SUM(CAST(julianday(?) - julianday(found_on) AS INTEGER)
                   BETWEEN 30 AND 89) AS days_30_to_89,
               MIN(found_on) AS oldest_found
        FROM lost_property WHERE status = 'held'
        GROUP BY location ORDER BY held DESC, location
        """,
        (day, day),
    )
    for place in ageing:
        place["stale_bp"] = share_bp(int(place["over_90_days"] or 0), int(place["held"]))
    return ageing


def membership_renewal_forecast(
    conn: Conn, *, as_of: str, horizon_days: int = 90
) -> list[dict[str, Any]]:
    """Memberships expiring inside a horizon, fees at risk per tier."""
    day = as_of_date(as_of)
    if isinstance(horizon_days, bool) or not 1 <= horizon_days <= 730:
        raise validation("horizon_invalid", "horizon_days must be 1..730")
    forecast = query_dicts(
        conn,
        """
        SELECT tier, COUNT(*) AS expiring, SUM(fee_cents) AS fees_at_risk_cents,
               MIN(ends_on) AS first_expiry, MAX(ends_on) AS last_expiry
        FROM memberships
        WHERE status = 'active' AND ends_on BETWEEN ? AND date(?, '+' || ? || ' days')
        GROUP BY tier ORDER BY fees_at_risk_cents DESC, tier
        """,
        (day, day, horizon_days),
    )
    total = sum(int(row["fees_at_risk_cents"]) for row in forecast)
    for row in forecast:
        row["risk_share_bp"] = share_bp(int(row["fees_at_risk_cents"]), total)
    return forecast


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
