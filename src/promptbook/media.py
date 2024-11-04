"""Production media assets and their usages.

Archive photos, recordings, and artwork carry usage
rights: an asset cannot be used after its rights lapse,
and cleared assets are the only ones marketing may draw on.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, mutation, query_dicts
from promptbook.timeutil import as_of_day, parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

MEDIA_KINDS = ("photo", "video", "audio", "poster", "programme")
ASSET_STATUSES = ("held", "cleared", "restricted", "retired")
ASSET_TRANSITIONS = {
    "held": ("cleared", "restricted", "retired"),
    "cleared": ("restricted", "retired"),
    "restricted": ("cleared", "retired"),
    "retired": (),
}
USAGE_CHANNELS = ("programme", "poster", "web", "social", "press", "archive")


@dataclass(frozen=True)
class MediaAsset(TimestampedRecord):
    code: str
    production_id: int | None
    kind: str
    title: str
    captured_on: str | None
    creator: str
    rights_until: str | None
    location: str
    status: str
    notes: str


_ASSETS = Family("media_assets", MediaAsset, "media_asset")
_ASSET_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "kind": ("choice", MEDIA_KINDS),
    "title": ("text", 200),
    "creator": ("optional_text", 160),
    "location": ("optional_text", 300),
    "notes": ("optional_text", 500),
}
get_asset = _ASSETS.get
list_assets = _ASSETS.lister("code", {"status": ASSET_STATUSES}, active=False)
update_asset = _ASSETS.updater(_ASSET_SPECS, unique_field="code")
set_asset_status = status_setter(
    "media_assets", "media_asset", get_asset, ASSET_STATUSES, ASSET_TRANSITIONS
)


def create_asset(
    conn: Conn,
    *,
    actor: str,
    production_id: int | None = None,
    captured_on: str | None = None,
    rights_until: str | None = None,
    now: Stamp = None,
    **values: Any,
) -> MediaAsset:
    """Register an archive asset with its rights window."""
    cleaned = clean_fields(values, _ASSET_SPECS, partial=False)
    require_present(cleaned, "media_asset", "code", "title")
    captured = parse_date("captured_on", captured_on) if captured_on else None
    rights = parse_date("rights_until", rights_until) if rights_until else None
    if captured is not None and rights is not None and rights < captured:
        raise conflict("media_rights_window", "rights cannot end before the asset was captured")
    if production_id is not None:
        get_production(conn, production_id)
    row = {
        **cleaned,
        "kind": cleaned.get("kind") or "photo",
        "production_id": production_id,
        "captured_on": captured.isoformat() if captured else None,
        "rights_until": rights.isoformat() if rights else None,
        "status": "held",
    }
    return _ASSETS.create(conn, row, actor, now, unique_field="code")


@dataclass(frozen=True)
class MediaUsage(TimestampedRecord):
    asset_id: int
    channel: str
    used_on: str
    campaign: str
    notes: str


_USAGES = Family("media_usages", MediaUsage, "media_usage")
_USAGE_SPECS: dict[str, FieldSpec] = {
    "channel": ("choice", USAGE_CHANNELS),
    "campaign": ("optional_text", 160),
    "notes": ("optional_text", 500),
}
get_usage = _USAGES.get
update_usage = _USAGES.updater(_USAGE_SPECS)
list_usages = _USAGES.child_lister(get_asset, "asset_id", "used_on")


def record_usage(
    conn: Conn,
    asset_id: int,
    *,
    actor: str,
    used_on: str,
    now: Stamp = None,
    **values: Any,
) -> MediaUsage:
    """Record a use, refusing lapsed rights and retired assets."""
    cleaned = clean_fields(values, _USAGE_SPECS, partial=False)
    require_present(cleaned, "media_usage", "channel")
    used = parse_date("used_on", used_on).isoformat()
    with mutation(conn, actor, now):
        asset = get_asset(conn, asset_id)
        if asset.status == "retired":
            raise conflict("media_asset_retired", f"asset {asset.code} is retired")
        if asset.rights_until is not None and used > asset.rights_until:
            raise conflict(
                "media_rights_lapsed",
                f"rights for {asset.code} ended {asset.rights_until}",
            )
        row = {**cleaned, "asset_id": asset_id, "used_on": used}
        return _USAGES.create(conn, row, actor, now)


def rights_expiring(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Assets whose usage rights lapse within sixty days."""
    rights_day = as_of_day(as_of)
    return query_dicts(
        conn,
        """
        SELECT id AS asset_id, code, kind, title, creator,
               rights_until, status,
               CAST(julianday(rights_until) - julianday(?)
                    AS INTEGER) AS days_left
        FROM media_assets
        WHERE status != 'retired' AND rights_until IS NOT NULL
          AND rights_until <= date(?, '+60 days')
        ORDER BY rights_until, code
        """,
        (rights_day, rights_day),
    )


def usage_by_channel(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Recorded uses per channel in a window."""
    start = parse_date("since", since).isoformat()
    end = parse_date("until", until).isoformat()
    return query_dicts(
        conn,
        """
        SELECT u.channel, COUNT(*) AS uses,
               COUNT(DISTINCT u.asset_id) AS assets,
               COUNT(DISTINCT u.campaign) AS campaigns
        FROM media_usages u
        WHERE u.used_on BETWEEN ? AND ?
        GROUP BY u.channel ORDER BY uses DESC, u.channel
        """,
        (start, end),
    )


def production_archive(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Every asset held for one production, with use counts."""
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT a.id AS asset_id, a.code, a.kind, a.title,
               a.captured_on, a.rights_until, a.status,
               COUNT(u.id) AS uses
        FROM media_assets a
        LEFT JOIN media_usages u ON u.asset_id = a.id
        WHERE a.production_id = ?
        GROUP BY a.id, a.code, a.kind, a.title, a.captured_on,
                 a.rights_until, a.status
        ORDER BY a.captured_on, a.code
        """,
        (production_id,),
    )
