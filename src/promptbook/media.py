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
from promptbook.timeutil import parse_date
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


