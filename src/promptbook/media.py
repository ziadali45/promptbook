"""Production media assets and their usages.

Archive photos, recordings, and artwork carry usage
rights: an asset cannot be used after its rights lapse,
and cleared assets are the only ones marketing may draw on.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.validation import FieldSpec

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
