"""Press invitations and marketing assets.

Quotes are only collected from attended invitations, and
an asset cannot be approved without a named approver;
split from campaign marketing.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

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
list_assets = _ASSETS.lister("code", choices={"status": ASSET_STATUSES}, active=False)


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


def _asset_guard(conn: Conn, item: Asset, target: str, extra: dict[str, Any]) -> None:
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
