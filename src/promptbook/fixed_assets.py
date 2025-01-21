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


def post_entry(
    conn: Conn,
    asset_id: int,
    *,
    actor: str,
    period_on: str,
    now: Stamp = None,
    **values: Any,
) -> DepreciationEntry:
    """Post depreciation, refusing to write below residual."""
    cleaned = clean_fields(values, _ENTRY_SPECS, partial=False)
    amount = int(cleaned.get("amount_cents") or 0)
    if amount <= 0:
        raise conflict("depreciation_amount_required", "an entry needs an amount")
    period_day = parse_date("period_on", period_on).isoformat()
    with mutation(conn, actor, now) as (_actor, stamp):
        asset = get_asset(conn, asset_id)
        if asset.status not in ("in_use", "maintenance"):
            raise conflict(
                "asset_not_depreciable", "only a live asset takes depreciation"
            )
        if period_day < asset.acquired_on:
            raise conflict(
                "depreciation_before_acquired",
                "depreciation cannot precede acquisition",
            )
        if amount > asset.depreciable_cents:
            raise conflict(
                "depreciation_below_residual",
                "entry would take book value below residual value",
            )
        duplicate = query_dicts(
            conn,
            """
            SELECT id FROM depreciation_entries
            WHERE asset_id = ? AND period_on = ? AND status = 'posted'
            """,
            (asset_id, period_day),
        )
        if duplicate:
            raise conflict(
                "depreciation_period_duplicate",
                "that period already has a posted entry",
            )
        row = {
            **cleaned,
            "asset_id": asset_id,
            "period_on": period_day,
            "amount_cents": amount,
            "method": cleaned.get("method") or "straight_line",
            "status": "posted",
        }
        entry = _ENTRIES.create(conn, row, actor, now)
        update_row(
            conn,
            "fixed_assets",
            asset_id,
            {
                "accumulated_cents": asset.accumulated_cents + amount,
                "updated_at": stamp,
            },
        )
        return entry


def reverse_entry(
    conn: Conn,
    entry_id: int,
    *,
    actor: str,
    now: Stamp = None,
) -> DepreciationEntry:
    """Reverse a posted entry and give its amount back."""
    with mutation(conn, actor, now) as (_actor, stamp):
        entry = get_entry(conn, entry_id)
        if entry.status != "posted":
            raise conflict(
                "depreciation_not_posted", "only a posted entry can be reversed"
            )
        asset = get_asset(conn, entry.asset_id)
        update_row(
            conn,
            "depreciation_entries",
            entry_id,
            {"status": "reversed", "updated_at": stamp},
        )
        update_row(
            conn,
            "fixed_assets",
            asset.id,
            {
                "accumulated_cents": asset.accumulated_cents - entry.amount_cents,
                "updated_at": stamp,
            },
        )
        return get_entry(conn, entry_id)


def register_by_category(conn: Conn) -> list[dict[str, Any]]:
    """Cost, accumulated depreciation, and book value by category."""
    return query_dicts(
        conn,
        """
        SELECT category, status, COUNT(*) AS assets,
               SUM(cost_cents) AS cost_cents,
               SUM(accumulated_cents) AS accumulated_cents,
               SUM(cost_cents - accumulated_cents) AS book_value_cents,
               SUM(residual_cents) AS residual_cents
        FROM fixed_assets
        GROUP BY category, status
        ORDER BY category, status
        """,
    )


def depreciation_due(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Live assets still carrying depreciable value, stalest first."""
    asset_day = as_of_day(as_of)
    return query_dicts(
        conn,
        """
        SELECT a.id AS asset_id, a.code AS asset_code,
               a.name AS asset_name, a.category,
               a.cost_cents - a.residual_cents - a.accumulated_cents
                   AS depreciable_cents,
               MAX(e.period_on) AS last_period_on,
               CAST(julianday(?) - julianday(
                   COALESCE(MAX(e.period_on), a.acquired_on)
               ) AS INTEGER) AS days_since_entry
        FROM fixed_assets a
        LEFT JOIN depreciation_entries e
          ON e.asset_id = a.id AND e.status = 'posted'
        WHERE a.status IN ('in_use', 'maintenance')
          AND a.cost_cents - a.residual_cents - a.accumulated_cents > 0
        GROUP BY a.id, a.code, a.name, a.category,
                 a.cost_cents, a.residual_cents,
                 a.accumulated_cents, a.acquired_on
        ORDER BY days_since_entry DESC, a.code
        """,
        (asset_day,),
    )
