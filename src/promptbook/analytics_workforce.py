"""Workforce analytics: contract horizon, cover, lateness, skills."""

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


def contract_expiry_horizon(
    conn: Conn, *, as_of: str, horizon_days: int = 60
) -> list[dict[str, Any]]:
    """Contracts ending inside a horizon, fees exposed per kind."""
    contract_day = as_of_date(as_of)
    if isinstance(horizon_days, bool) or not 1 <= horizon_days <= 730:
        raise validation("horizon_invalid", "horizon_days must be 1..730")
    contract_horizons = query_dicts(
        conn,
        """
        SELECT kind, COUNT(*) AS contracts,
               COUNT(DISTINCT person_id) AS people,
               COALESCE(SUM(fee_cents), 0) AS fees_cents,
               MIN(ends_on) AS first_end, MAX(ends_on) AS last_end
        FROM contracts
        WHERE status IN ('signed', 'active')
          AND ends_on BETWEEN ? AND date(?, '+' || ? || ' days')
        GROUP BY kind ORDER BY fees_cents DESC, kind
        """,
        (contract_day, contract_day, horizon_days),
    )
    contract_total = sum(
        int(contract_horizon["fees_cents"]) for contract_horizon in contract_horizons
    )
    for contract_horizon in contract_horizons:
        contract_horizon["fee_share_bp"] = share_bp(
            int(contract_horizon["fees_cents"]), contract_total
        )
    return contract_horizons


def cover_depth_by_production(conn: Conn) -> list[dict[str, Any]]:
    """Understudy cover: roles with a cover against roles without."""
    depth = query_dicts(
        conn,
        """
        SELECT p.title,
               COUNT(DISTINCT r.id) AS roles,
               COUNT(DISTINCT CASE WHEN c.is_cover = 1
                                   AND c.status = 'accepted'
                              THEN r.id END) AS covered_roles,
               COALESCE(SUM(CASE WHEN c.is_cover = 1
                                 AND c.status = 'accepted'
                            THEN 1 ELSE 0 END), 0) AS covers
        FROM productions p
        JOIN roles r ON r.production_id = p.id AND r.active = 1
        LEFT JOIN castings c ON c.role_id = r.id
        WHERE p.active = 1
        GROUP BY p.id, p.title ORDER BY p.title
        """,
    )
    return with_share(depth, "cover_bp", "covered_roles", "roles")


def late_arrival_rate(
    conn: Conn, *, since: str, until: str, limit: int = 50
) -> list[dict[str, Any]]:
    """People most often late to rehearsal calls in a window."""
    latecomers = query_dicts(
        conn,
        """
        SELECT p.name, COUNT(*) AS calls,
               SUM(c.status = 'late') AS late,
               SUM(c.status = 'absent') AS absent,
               SUM(c.status IN ('attended', 'late')) AS present
        FROM rehearsal_calls c
        JOIN rehearsals r ON r.id = c.rehearsal_id
        JOIN people p ON p.id = c.person_id
        WHERE r.rehearsal_on BETWEEN ? AND ?
          AND c.status IN ('attended', 'late', 'absent', 'excused')
        GROUP BY p.id, p.name
        HAVING late > 0
        ORDER BY late DESC, p.name LIMIT ?
        """,
        (*window(since, until), require_limit(limit)),
    )
    return with_share(latecomers, "late_bp", "late", "calls")


def skill_level_mix(conn: Conn) -> list[dict[str, Any]]:
    """Recorded skills by proficiency level, people behind them."""
    levels = query_dicts(
        conn,
        """
        SELECT level, COUNT(*) AS records,
               COUNT(DISTINCT person_id) AS people,
               COUNT(DISTINCT skill) AS distinct_skills
        FROM person_skills
        GROUP BY level ORDER BY records DESC, level
        """,
    )
    return with_total_share(levels, "record_share_bp", "records")
