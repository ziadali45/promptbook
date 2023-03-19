"""Ticketing: ticket types and box-office sales.

Sales are exact USD cents. A sale cannot exceed the
performance capacity or its ticket type allocation, and
only performances on sale (or sold out, for returns) take
sales. Refunds and exchanges are status moves, never
deletions, so the box office can reconcile.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date
from promptbook.transitions import apply_status, check_transition
from promptbook.validation import FieldSpec, clean_fields, require_present

CHANNELS = ("box_office", "online", "phone", "group", "comp")
SALE_STATUSES = ("confirmed", "refunded", "exchanged", "cancelled")
SALE_TRANSITIONS = {
    "confirmed": ("refunded", "exchanged", "cancelled"),
    "refunded": (),
    "exchanged": (),
    "cancelled": (),
}


@dataclass(frozen=True)
class TicketType(TimestampedRecord):
    performance_id: int
    code: str
    name: str
    price_cents: int
    allocation: int | None
    active: int


_TYPES = Family("ticket_types", TicketType, "ticket_type")
_TYPE_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 120),
    "price_cents": ("money_cents", (0, 10_000_000, False)),
    "allocation": ("int", (0, 100000, False)),
}

get_ticket_type = _TYPES.get
list_ticket_types = _TYPES.child_lister(
    get_performance, "performance_id", "code"
)
set_ticket_type_active = _TYPES.active


def create_ticket_type(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    now: Stamp = None,
    **values: Any,
) -> TicketType:
    get_performance(conn, performance_id)
    cleaned = clean_fields(values, _TYPE_SPECS, partial=False)
    require_present(cleaned, "ticket_type", "code", "name")
    row = {
        **cleaned,
        "performance_id": performance_id,
        "price_cents": cleaned.get("price_cents") or 0,
        "active": 1,
    }
    return _TYPES.create(
        conn,
        row,
        actor,
        now,
        unique_field="code",
        unique_scope={"performance_id": performance_id},
    )
