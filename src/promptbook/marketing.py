"""Marketing: campaigns, press, and assets.

Spend is refused outside the campaign window and beyond
its budget, so the channel report can be trusted against
the money actually authorised.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date, parse_window
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

CAMPAIGN_STATUSES = ("planned", "live", "paused", "ended", "cancelled")
CAMPAIGN_TRANSITIONS = {
    "planned": ("live", "cancelled"),
    "live": ("paused", "ended"),
    "paused": ("live", "ended"),
    "ended": (),
    "cancelled": (),
}
CHANNELS = ("print", "social", "search", "radio", "outdoor", "email", "partner")


@dataclass(frozen=True)
class Campaign(TimestampedRecord):
    production_id: int | None
    code: str
    name: str
    status: str
    starts_on: str
    ends_on: str
    budget_cents: int
    notes: str


_CAMPAIGNS = Family("campaigns", Campaign, "campaign")
_CAMPAIGN_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 160),
    "budget_cents": ("money_cents", (0, 2_000_000_000, False)),
    "notes": ("optional_text", 500),
}
get_campaign = _CAMPAIGNS.get
update_campaign = _CAMPAIGNS.updater(_CAMPAIGN_SPECS, unique_field="code")
list_campaigns = _CAMPAIGNS.lister(
    "starts_on", choices={"status": CAMPAIGN_STATUSES}, active=False
)
set_campaign_status = status_setter(
    "campaigns",
    "campaign",
    get_campaign,
    CAMPAIGN_STATUSES,
    CAMPAIGN_TRANSITIONS,
)


def create_campaign(
    conn: Conn,
    *,
    actor: str,
    starts_on: str,
    ends_on: str,
    production_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> Campaign:
    if production_id is not None:
        get_production(conn, production_id)
    cleaned = clean_fields(values, _CAMPAIGN_SPECS, partial=False)
    require_present(cleaned, "campaign", "code", "name")
    start, end = parse_window("starts_on", starts_on, "ends_on", ends_on)
    row = {
        **cleaned,
        "production_id": production_id,
        "starts_on": start.isoformat(),
        "ends_on": end.isoformat(),
        "budget_cents": cleaned.get("budget_cents") or 0,
        "status": "planned",
    }
    return _CAMPAIGNS.create(conn, row, actor, now, unique_field="code")


@dataclass(frozen=True)
class CampaignSpend(TimestampedRecord):
    campaign_id: int
    channel: str
    spent_on: str
    amount_cents: int
    attributed_cents: int
    notes: str


_SPEND = Family("campaign_spend", CampaignSpend, "campaign_spend")
_SPEND_SPECS: dict[str, FieldSpec] = {
    "channel": ("choice", CHANNELS),
    "amount_cents": ("money_cents", (1, 2_000_000_000, False)),
    "attributed_cents": ("money_cents", (0, 2_000_000_000, False)),
    "notes": ("optional_text", 500),
}
get_campaign_spend = _SPEND.get
update_campaign_spend = _SPEND.updater(_SPEND_SPECS)
list_campaign_spend = _SPEND.child_lister(
    get_campaign, "campaign_id", "spent_on"
)


def record_spend(
    conn: Conn,
    campaign_id: int,
    *,
    actor: str,
    spent_on: str,
    now: Stamp = None,
    **values: Any,
) -> CampaignSpend:
    campaign = get_campaign(conn, campaign_id)
    if campaign.status not in ("live", "paused"):
        raise conflict("campaign_not_live", "spend needs a live campaign")
    cleaned = clean_fields(values, _SPEND_SPECS, partial=False)
    require_present(cleaned, "campaign_spend", "channel", "amount_cents")
    day = parse_date("spent_on", spent_on)
    if not campaign.starts_on <= day.isoformat() <= campaign.ends_on:
        raise conflict("spend_outside_campaign", "spent_on is outside the campaign")
    spent = conn.execute(
        "SELECT COALESCE(SUM(amount_cents), 0) FROM campaign_spend"
        " WHERE campaign_id = ?",
        (campaign_id,),
    ).fetchone()[0]
    if int(spent) + int(cleaned["amount_cents"]) > campaign.budget_cents:
        raise conflict("campaign_over_budget", "spend exceeds the campaign budget")
    row = {
        **cleaned,
        "campaign_id": campaign_id,
        "spent_on": day.isoformat(),
        "attributed_cents": cleaned.get("attributed_cents") or 0,
    }
    return _SPEND.create(conn, row, actor, now)


def channel_report(conn: Conn, campaign_id: int) -> list[dict[str, Any]]:
    """Spend and attributed sales per channel."""
    get_campaign(conn, campaign_id)
    return query_dicts(
        conn,
        """
        SELECT channel, COUNT(*) AS entries,
               SUM(amount_cents) AS spent_cents,
               SUM(attributed_cents) AS attributed_cents
        FROM campaign_spend
        WHERE campaign_id = ?
        GROUP BY channel
        ORDER BY spent_cents DESC, channel
        """,
        (campaign_id,),
    )


def campaign_summary(conn: Conn, campaign_id: int) -> dict[str, Any]:
    campaign = get_campaign(conn, campaign_id)
    rows = channel_report(conn, campaign_id)
    spent = sum(int(row["spent_cents"]) for row in rows)
    attributed = sum(int(row["attributed_cents"]) for row in rows)
    return {
        "campaign_id": campaign_id,
        "code": campaign.code,
        "status": campaign.status,
        "budget_cents": campaign.budget_cents,
        "spent_cents": spent,
        "remaining_cents": campaign.budget_cents - spent,
        "attributed_cents": attributed,
        "channels": len(rows),
    }


PRESS_STATUSES = ("invited", "confirmed", "attended", "declined", "no_show")
PRESS_TRANSITIONS = {
    "invited": ("confirmed", "declined"),
    "confirmed": ("attended", "no_show", "declined"),
    "attended": (),
    "declined": ("invited",),
    "no_show": (),
}


@dataclass(frozen=True)
class PressInvitation(TimestampedRecord):
    performance_id: int
    outlet: str
    reviewer: str
    seats: int
    status: str
    quote: str
    notes: str


_PRESS = Family("press_invitations", PressInvitation, "press_invitation")
_PRESS_SPECS: dict[str, FieldSpec] = {
    "outlet": ("text", 160),
    "reviewer": ("optional_text", 120),
    "seats": ("int", (1, 10, False)),
    "quote": ("optional_text", 500),
    "notes": ("optional_text", 500),
}
get_press_invitation = _PRESS.get
update_press_invitation = _PRESS.updater(_PRESS_SPECS)
list_press_invitations = _PRESS.child_lister(
    get_performance, "performance_id", "outlet", status_choices=PRESS_STATUSES
)
set_press_invitation_status = status_setter(
    "press_invitations",
    "press_invitation",
    get_press_invitation,
    PRESS_STATUSES,
    PRESS_TRANSITIONS,
)


def invite_press(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    now: Stamp = None,
    **values: Any,
) -> PressInvitation:
    get_performance(conn, performance_id)
    cleaned = clean_fields(values, _PRESS_SPECS, partial=False)
    require_present(cleaned, "press_invitation", "outlet")
    clash = conn.execute(
        "SELECT id FROM press_invitations WHERE performance_id = ?"
        " AND outlet = ? AND status NOT IN ('declined', 'no_show')",
        (performance_id, cleaned["outlet"]),
    ).fetchone()
    if clash is not None:
        raise conflict("press_already_invited", "that outlet is already invited")
    row = {
        **cleaned,
        "performance_id": performance_id,
        "seats": cleaned.get("seats") or 2,
        "status": "invited",
    }
    return _PRESS.create(conn, row, actor, now)


def press_quotes(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Attended reviewers' quotes for a production."""
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT p.outlet, p.reviewer, p.quote
        FROM press_invitations p
        JOIN performances f ON f.id = p.performance_id
        WHERE f.production_id = ? AND p.status = 'attended'
          AND p.quote != ''
        ORDER BY p.outlet
        """,
        (production_id,),
    )


ASSET_KINDS = ("poster", "programme", "photo", "video", "copy", "listing")
ASSET_STATUSES = ("draft", "in_review", "approved", "published", "retired")
ASSET_TRANSITIONS = {
    "draft": ("in_review", "retired"),
    "in_review": ("approved", "draft"),
    "approved": ("published", "in_review"),
    "published": ("retired",),
    "retired": (),
}


@dataclass(frozen=True)
class Asset(TimestampedRecord):
    production_id: int | None
    code: str
    kind: str
    title: str
    status: str
    approved_by: str
    notes: str


_ASSETS = Family("assets", Asset, "asset")
_ASSET_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "kind": ("choice", ASSET_KINDS),
    "title": ("text", 200),
    "approved_by": ("optional_text", 120),
    "notes": ("optional_text", 500),
}
get_asset = _ASSETS.get
update_asset = _ASSETS.updater(_ASSET_SPECS, unique_field="code")
list_assets = _ASSETS.lister(
    "code", choices={"status": ASSET_STATUSES}, active=False
)


def create_asset(
    conn: Conn,
    *,
    actor: str,
    production_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> Asset:
    if production_id is not None:
        get_production(conn, production_id)
    cleaned = clean_fields(values, _ASSET_SPECS, partial=False)
    require_present(cleaned, "asset", "code", "kind", "title")
    row = {**cleaned, "production_id": production_id, "status": "draft"}
    return _ASSETS.create(conn, row, actor, now, unique_field="code")


def _asset_guard(
    conn: Conn, item: Asset, target: str, extra: dict[str, Any]
) -> None:
    approver = str(extra.pop("approved_by", None) or "").strip()
    if target == "approved":
        if not approver and not item.approved_by.strip():
            raise conflict("asset_approver_required", "approval names the approver")
        if approver:
            extra["approved_by"] = approver


set_asset_status = status_setter(
    "assets",
    "asset",
    get_asset,
    ASSET_STATUSES,
    ASSET_TRANSITIONS,
    guard=_asset_guard,
)
