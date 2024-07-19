"""Storage units and stored items.

Sets, props, and costumes live somewhere between
productions. Items draw against unit capacity, and
removal is a dated status change, never a delete.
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

ITEM_STATUSES = ("stored", "removed", "disposed", "lost")
ITEM_TRANSITIONS = {
    "stored": ("removed", "disposed", "lost"),
    "removed": ("stored",),
    "disposed": (),
    "lost": ("stored",),
}
_STORE_MONEY = ("money_cents", (0, 100_000_000, False))


@dataclass(frozen=True)
class StorageUnit(TimestampedRecord):
    code: str
    name: str
    location: str
    capacity_items: int
    monthly_cost_cents: int
    notes: str
    active: int


_UNITS = Family("storage_units", StorageUnit, "storage_unit")
_UNIT_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 160),
    "location": ("optional_text", 200),
    "capacity_items": ("int", (1, 100000, False)),
    "monthly_cost_cents": _STORE_MONEY,
    "notes": ("optional_text", 500),
}
create_unit = _UNITS.creator(
    _UNIT_SPECS,
    "code",
    "name",
    defaults={"capacity_items": 100, "monthly_cost_cents": 0},
    unique_field="code",
)
get_unit = _UNITS.get
list_units = _UNITS.lister("code")
update_unit = _UNITS.updater(_UNIT_SPECS, unique_field="code")
set_unit_active = _UNITS.active


@dataclass(frozen=True)
class StoredItem(TimestampedRecord):
    unit_id: int
    production_id: int | None
    label: str
    quantity: int
    stored_on: str
    removed_on: str | None
    status: str
    notes: str


_ITEMS = Family("stored_items", StoredItem, "stored_item")
_ITEM_SPECS: dict[str, FieldSpec] = {
    "label": ("text", 200),
    "quantity": ("int", (1, 100000, False)),
    "notes": ("optional_text", 500),
}
get_item = _ITEMS.get
update_item = _ITEMS.updater(_ITEM_SPECS)
list_items = _ITEMS.child_lister(get_unit, "unit_id", "stored_on", ITEM_STATUSES)


def store_item(
    conn: Conn,
    unit_id: int,
    *,
    actor: str,
    stored_on: str,
    production_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> StoredItem:
    """Store items against unit capacity."""
    cleaned = clean_fields(values, _ITEM_SPECS, partial=False)
    require_present(cleaned, "stored_item", "label")
    quantity = int(cleaned.get("quantity") or 1)
    if production_id is not None:
        get_production(conn, production_id)
    with mutation(conn, actor, now):
        unit = get_unit(conn, unit_id)
        if not unit.active:
            raise conflict("storage_unit_inactive", "inactive unit takes no items")
        held = query_dicts(
            conn,
            "SELECT COALESCE(SUM(quantity), 0) AS held FROM stored_items"
            " WHERE unit_id = ? AND status = 'stored'",
            (unit_id,),
        )[0]
        if int(held["held"]) + quantity > unit.capacity_items:
            raise conflict("storage_unit_full", "items exceed unit capacity")
        row = {
            **cleaned,
            "unit_id": unit_id,
            "production_id": production_id,
            "quantity": quantity,
            "stored_on": parse_date("stored_on", stored_on).isoformat(),
            "status": "stored",
        }
        return _ITEMS.create(conn, row, actor, now)


def _item_guard(conn: Conn, item: StoredItem, target: str, extra: dict[str, Any]) -> None:
    if target == "removed" and not extra.get("removed_on"):
        raise conflict("item_removal_date_required", "removal needs a date")


set_item_status = status_setter(
    "stored_items", "stored_item", get_item, ITEM_STATUSES, ITEM_TRANSITIONS, guard=_item_guard
)


def unit_summary(conn: Conn) -> list[dict[str, Any]]:
    """Held items, headroom, and monthly cost per unit."""
    return query_dicts(
        conn,
        """
        SELECT u.id AS unit_id, u.code, u.name, u.capacity_items,
               u.monthly_cost_cents, u.active,
               COALESCE(SUM(CASE WHEN i.status = 'stored'
                            THEN i.quantity ELSE 0 END), 0) AS held_items,
               COUNT(i.id) AS item_records
        FROM storage_units u
        LEFT JOIN stored_items i ON i.unit_id = u.id
        GROUP BY u.id, u.code, u.name, u.capacity_items,
                 u.monthly_cost_cents, u.active
        ORDER BY u.code
        """,
    )


def production_storage(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Everything stored for one production, by unit."""
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT u.code AS unit_code, i.label, i.quantity,
               i.stored_on, i.status
        FROM stored_items i
        JOIN storage_units u ON u.id = i.unit_id
        WHERE i.production_id = ?
        ORDER BY u.code, i.label
        """,
        (production_id,),
    )
