"""Fixed assets and their depreciation entries.

Depreciation moves the accumulated total in the same
transaction that records it; book value never falls below
residual value, and reversing an entry gives it back.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, mutation, query_dicts, update_row
from promptbook.timeutil import as_of_day, parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

ASSET_CATEGORIES = (
    "equipment",
    "lighting",
    "sound",
    "set",
    "costume_stock",
    "vehicle",
    "building",
    "other",
)
ASSET_STATUSES = ("in_use", "maintenance", "disposed", "retired")
ASSET_TRANSITIONS = {
    "in_use": ("maintenance", "disposed", "retired"),
    "maintenance": ("in_use", "disposed", "retired"),
    "disposed": (),
    "retired": ("in_use",),
}
@dataclass(frozen=True)
class FixedAsset(TimestampedRecord):
    code: str
    name: str
    category: str
    location: str
    production_id: int | None
    acquired_on: str
    cost_cents: int
    residual_cents: int
    useful_life_months: int
    accumulated_cents: int
    disposed_on: str | None
    status: str
    notes: str
