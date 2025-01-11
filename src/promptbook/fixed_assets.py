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
DEPRECIATION_METHODS = ("straight_line", "reducing_balance")
ENTRY_STATUSES = ("posted", "reversed")
_ASSET_MONEY = ("money_cents", (0, 2_000_000_000, False))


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

    @property
    def book_value_cents(self) -> int:
        return self.cost_cents - self.accumulated_cents

    @property
    def depreciable_cents(self) -> int:
        return self.cost_cents - self.residual_cents - self.accumulated_cents


_ASSETS = Family("fixed_assets", FixedAsset, "fixed_asset")
_ASSET_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 160),
    "category": ("choice", ASSET_CATEGORIES),
    "location": ("optional_text", 160),
    "cost_cents": _ASSET_MONEY,
    "residual_cents": _ASSET_MONEY,
    "useful_life_months": ("int", (1, 600, False)),
    "notes": ("optional_text", 500),
}
get_asset = _ASSETS.get
list_assets = _ASSETS.lister(
    "code", {"status": ASSET_STATUSES, "category": ASSET_CATEGORIES}, active=False
)
update_asset = _ASSETS.updater(_ASSET_SPECS, unique_field="code")


def _asset_values(row: dict[str, Any]) -> None:
    if not row.get("cost_cents"):
        raise conflict("asset_cost_required", "an asset needs a purchase cost")
    if int(row.get("residual_cents") or 0) > int(row["cost_cents"]):
        raise conflict(
            "asset_residual_over_cost", "residual value cannot exceed purchase cost"
        )


create_asset = _ASSETS.creator(
    _ASSET_SPECS,
    "code",
    "name",
    defaults={
        "category": "equipment",
        "cost_cents": 0,
        "residual_cents": 0,
        "useful_life_months": 60,
        "accumulated_cents": 0,
        "status": "in_use",
    },
    active=False,
    dates=("acquired_on",),
    required_dates=("acquired_on",),
    refs=(("production_id", get_production),),
    row_guard=_asset_values,
    unique_field="code",
)



def _asset_guard(
    conn: Conn,
    asset: FixedAsset,
    target: str,
    extra: dict[str, Any],
) -> None:
    if extra.get("disposed_on") is None:
        extra.pop("disposed_on", None)
    if target in ("disposed", "retired"):
        disposed_raw = extra.get("disposed_on") or asset.disposed_on
        if not disposed_raw:
            raise conflict("asset_disposed_on_required", "record the disposal date")
        disposed_day = parse_date("disposed_on", str(disposed_raw)).isoformat()
        if disposed_day < asset.acquired_on:
            raise conflict(
                "asset_disposed_before_acquired",
                "an asset cannot leave before it was acquired",
            )
        extra["disposed_on"] = disposed_day
    if target == "in_use":
        extra["disposed_on"] = None


set_asset_status = status_setter(
    "fixed_assets",
    "fixed_asset",
    get_asset,
    ASSET_STATUSES,
    ASSET_TRANSITIONS,
    guard=_asset_guard,
)


@dataclass(frozen=True)
class DepreciationEntry(TimestampedRecord):
    asset_id: int
    period_on: str
    amount_cents: int
    method: str
    status: str
    notes: str


_ENTRIES = Family("depreciation_entries", DepreciationEntry, "depreciation_entry")
_ENTRY_SPECS: dict[str, FieldSpec] = {
    "amount_cents": _ASSET_MONEY,
    "method": ("choice", DEPRECIATION_METHODS),
    "notes": ("optional_text", 500),
}
get_entry = _ENTRIES.get
update_entry = _ENTRIES.updater(_ENTRY_SPECS)
list_entries = _ENTRIES.child_lister(
    get_asset, "asset_id", "period_on", ENTRY_STATUSES
)
