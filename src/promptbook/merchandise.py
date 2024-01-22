"""Merchandise register and foyer sales.

A sale draws stock down in the same transaction that
records it, and a sale that would take stock below zero
is refused rather than clamped; split from front of house.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, mutation, query_dicts, update_row
from promptbook.timeutil import parse_date
from promptbook.validation import FieldSpec, clean_fields


@dataclass(frozen=True)
class Merchandise(TimestampedRecord):
    code: str
    name: str
    price_cents: int
    stock: int
    notes: str
    active: int


_MERCH = Family("merchandise", Merchandise, "merchandise")
_MERCH_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 160),
    "price_cents": ("money_cents", (0, 10_000_000, False)),
    "stock": ("int", (0, 1_000_000, False)),
    "notes": ("optional_text", 500),
}
create_merchandise = _MERCH.creator(
    _MERCH_SPECS,
    "code",
    "name",
    defaults={"price_cents": 0, "stock": 0},
    unique_field="code",
)
get_merchandise = _MERCH.get
list_merchandise = _MERCH.lister("code")
update_merchandise = _MERCH.updater(_MERCH_SPECS, unique_field="code")
set_merchandise_active = _MERCH.active

MERCH_CHANNELS = ("foyer", "online", "tour", "other")


@dataclass(frozen=True)
class MerchSale(TimestampedRecord):
    merchandise_id: int
    performance_id: int | None
    sold_on: str
    quantity: int
    unit_price_cents: int
    total_cents: int
    channel: str
    notes: str


_SALES = Family("merch_sales", MerchSale, "merch_sale")
_SALE_SPECS: dict[str, FieldSpec] = {
    "quantity": ("int", (1, 100000, False)),
    "channel": ("choice", MERCH_CHANNELS),
    "notes": ("optional_text", 500),
}
get_merch_sale = _SALES.get
update_merch_sale = _SALES.updater(
    {"channel": ("choice", MERCH_CHANNELS), "notes": ("optional_text", 500)}
)
list_merch_sales = _SALES.child_lister(get_merchandise, "merchandise_id", "sold_on")


def sell_merchandise(
    conn: Conn,
    merchandise_id: int,
    *,
    actor: str,
    sold_on: str,
    performance_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> MerchSale:
    if performance_id is not None:
        get_performance(conn, performance_id)
    cleaned = clean_fields(values, _SALE_SPECS, partial=False)
    quantity = cleaned.get("quantity") or 1
    with mutation(conn, actor, now) as (_actor, stamp):
        item = get_merchandise(conn, merchandise_id)
        if not item.active:
            raise conflict("merchandise_inactive", "inactive merchandise cannot be sold")
        if quantity > item.stock:
            raise conflict("merchandise_out_of_stock", "sale exceeds stock on hand")
        update_row(
            conn,
            "merchandise",
            merchandise_id,
            {"stock": item.stock - quantity, "updated_at": stamp},
        )
        return _SALES.create(
            conn,
            {
                **cleaned,
                "merchandise_id": merchandise_id,
                "performance_id": performance_id,
                "sold_on": parse_date("sold_on", sold_on).isoformat(),
                "quantity": quantity,
                "unit_price_cents": item.price_cents,
                "total_cents": item.price_cents * quantity,
                "channel": cleaned.get("channel") or "foyer",
            },
            actor,
            now,
        )


def merch_summary(conn: Conn) -> list[dict[str, Any]]:
    """Units and revenue per merchandise line, best first."""
    return query_dicts(
        conn,
        """
        SELECT m.code, m.name, m.stock,
               COALESCE(SUM(s.quantity), 0) AS units_sold,
               COALESCE(SUM(s.total_cents), 0) AS revenue_cents
        FROM merchandise m LEFT JOIN merch_sales s ON s.merchandise_id = m.id
        GROUP BY m.id, m.code, m.name, m.stock ORDER BY revenue_cents DESC, m.code
        """,
    )
