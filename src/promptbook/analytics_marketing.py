"""Marketing analytics: campaign spend, attribution, press, assets."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import (
    require_limit,
    share_bp,
    window,
    with_share,
    with_total_share,
)
from promptbook.store import Conn, query_dicts


def campaign_return(conn: Conn, *, limit: int = 50) -> list[dict[str, Any]]:
    """Spend versus attributed revenue per campaign."""
    campaign_returns = query_dicts(
        conn,
        """
        SELECT c.id AS campaign_id, c.code, c.name, c.status,
               c.budget_cents,
               COALESCE(SUM(s.amount_cents), 0) AS spent_cents,
               COALESCE(SUM(s.attributed_cents), 0) AS attributed_cents,
               COUNT(s.id) AS spend_lines
        FROM campaigns c
        LEFT JOIN campaign_spend s ON s.campaign_id = c.id
        GROUP BY c.id, c.code, c.name, c.status, c.budget_cents
        ORDER BY spent_cents DESC, c.code LIMIT ?
        """,
        (require_limit(limit),),
    )
    for campaign_return_row in campaign_returns:
        campaign_return_row["budget_used_bp"] = share_bp(
            int(campaign_return_row["spent_cents"]),
            int(campaign_return_row["budget_cents"]),
        )
        campaign_return_row["return_bp"] = share_bp(
            int(campaign_return_row["attributed_cents"]),
            int(campaign_return_row["spent_cents"]),
        )
    return campaign_returns


def press_conversion(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Press invitations, attendance, and quote yield per outlet."""
    press_start, press_end = window(since, until)
    press_outlets = query_dicts(
        conn,
        """
        SELECT i.outlet, COUNT(*) AS invitations,
               SUM(i.status = 'attended') AS attended,
               SUM(i.status = 'declined') AS declined,
               SUM(i.quote != '') AS quotes, SUM(i.seats) AS seats_offered
        FROM press_invitations i
        JOIN performances perf ON perf.id = i.performance_id
        WHERE perf.performance_on BETWEEN ? AND ?
        GROUP BY i.outlet ORDER BY invitations DESC, i.outlet
        """,
        (press_start, press_end),
    )
    return with_share(press_outlets, "attendance_bp", "attended", "invitations")


def asset_approval(conn: Conn) -> list[dict[str, Any]]:
    """Marketing asset approval state per kind."""
    assets = query_dicts(
        conn,
        """
        SELECT kind, COUNT(*) AS assets,
               SUM(status = 'approved') AS approved,
               SUM(status = 'draft') AS drafts,
               SUM(approved_by != '') AS signed_off
        FROM assets GROUP BY kind ORDER BY assets DESC, kind
        """,
    )
    for group in assets:
        group["approved_bp"] = share_bp(int(group["approved"] or 0), int(group["assets"]))
    return assets


def channel_efficiency(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Marketing spend efficiency per channel across all campaigns."""
    channel_start, channel_end = window(since, until)
    marketing_channels = query_dicts(
        conn,
        """
        SELECT channel, COUNT(*) AS spend_lines,
               SUM(amount_cents) AS spent_cents,
               SUM(attributed_cents) AS attributed_cents,
               COUNT(DISTINCT campaign_id) AS campaigns
        FROM campaign_spend
        WHERE spent_on BETWEEN ? AND ?
        GROUP BY channel ORDER BY spent_cents DESC, channel
        """,
        (channel_start, channel_end),
    )
    for marketing_channel in marketing_channels:
        marketing_channel["return_bp"] = share_bp(
            int(marketing_channel["attributed_cents"]),
            int(marketing_channel["spent_cents"]),
        )
    return marketing_channels


def campaign_spend_pace(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Weekly marketing spend and attributed revenue pace."""
    pace_start, pace_end = window(since, until)
    weekly_spend = query_dicts(
        conn,
        """
        SELECT strftime('%Y-W%W', spent_on) AS week,
               COUNT(*) AS spend_lines,
               SUM(amount_cents) AS spent_cents,
               SUM(attributed_cents) AS attributed_cents
        FROM campaign_spend
        WHERE spent_on BETWEEN ? AND ?
        GROUP BY week ORDER BY week
        """,
        (pace_start, pace_end),
    )
    cumulative_spend = 0
    for spend_week in weekly_spend:
        cumulative_spend += int(spend_week["spent_cents"])
        spend_week["cumulative_spent_cents"] = cumulative_spend
    return weekly_spend


def asset_pipeline_by_kind(conn: Conn) -> list[dict[str, Any]]:
    """Marketing assets by kind, approved share of everything made."""
    pipeline = query_dicts(
        conn,
        """
        SELECT kind, COUNT(*) AS assets,
               SUM(status IN ('approved', 'published')) AS approved,
               SUM(status = 'in_review') AS in_review,
               SUM(status = 'draft') AS drafts
        FROM assets
        GROUP BY kind ORDER BY assets DESC, kind
        """,
    )
    return with_share(pipeline, "approved_bp", "approved", "assets")


def press_outlet_yield(
    conn: Conn, *, since: str, until: str, limit: int = 50
) -> list[dict[str, Any]]:
    """Which outlets actually show up when invited."""
    outlets = query_dicts(
        conn,
        """
        SELECT i.outlet, COUNT(*) AS invitations,
               SUM(i.status = 'attended') AS attended,
               SUM(i.status = 'no_show') AS no_shows,
               COALESCE(SUM(i.seats), 0) AS seats_offered
        FROM press_invitations i
        JOIN performances p ON p.id = i.performance_id
        WHERE p.performance_on BETWEEN ? AND ?
        GROUP BY i.outlet
        ORDER BY attended DESC, invitations DESC, i.outlet LIMIT ?
        """,
        (*window(since, until), require_limit(limit)),
    )
    return with_share(outlets, "attendance_bp", "attended", "invitations")


def campaign_status_mix(conn: Conn) -> list[dict[str, Any]]:
    """Campaigns and their budgets grouped by lifecycle status."""
    statuses = query_dicts(
        conn,
        """
        SELECT status, COUNT(*) AS campaigns,
               COALESCE(SUM(budget_cents), 0) AS budget_cents,
               COUNT(DISTINCT production_id) AS productions
        FROM campaigns
        GROUP BY status ORDER BY campaigns DESC, status
        """,
    )
    return with_total_share(statuses, "budget_share_bp", "budget_cents")
