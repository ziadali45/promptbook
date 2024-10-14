"""Seat sections and performance seat holds.

Holds reserve seats in one section for one performance
without selling them; held and confirmed seats together
can never pass the section capacity for that performance.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, mutation, query_dicts
from promptbook.timeutil import as_of_day, parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present
from promptbook.venues import get_venue


@dataclass(frozen=True)
class SeatSection(TimestampedRecord):
    code: str
    venue_id: int
    name: str
    capacity: int
    price_cents: int
    active: int
    notes: str


_SECTIONS = Family("seat_sections", SeatSection, "seat_section")
_SECTION_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 120),
    "capacity": ("int", (0, 100000, False)),
    "price_cents": ("money_cents", (0, 10_000_000, False)),
    "notes": ("optional_text", 500),
}
get_section = _SECTIONS.get
update_section = _SECTIONS.updater(_SECTION_SPECS, unique_field="code")
list_sections = _SECTIONS.lister("code")
set_section_active = _SECTIONS.active


def create_section(
    conn: Conn, *, actor: str, venue_id: int, now: Stamp = None, **values: Any
) -> SeatSection:
    """Register a seating section inside one venue."""
    section_values = clean_fields(values, _SECTION_SPECS, partial=False)
    require_present(section_values, "seat_section", "code", "name")
    get_venue(conn, venue_id)
    section_row = {
        **section_values,
        "venue_id": venue_id,
        "capacity": section_values.get("capacity") or 0,
        "price_cents": section_values.get("price_cents") or 0,
        "active": 1,
    }
    return _SECTIONS.create(conn, section_row, actor, now, unique_field="code")

HOLD_STATUSES = ("held", "confirmed", "released", "expired")
HOLD_TRANSITIONS = {
    "held": ("confirmed", "released", "expired"),
    "confirmed": ("released",),
    "released": ("held",),
    "expired": ("held",),
}


@dataclass(frozen=True)
class SeatHold(TimestampedRecord):
    section_id: int
    performance_id: int
    holder: str
    seats: int
    held_on: str
    expires_on: str | None
    status: str
    notes: str


_HOLDS = Family("seat_holds", SeatHold, "seat_hold")
_HOLD_SPECS: dict[str, FieldSpec] = {
    "holder": ("text", 160),
    "seats": ("int", (1, 10000, False)),
    "notes": ("optional_text", 500),
}
get_hold = _HOLDS.get
update_hold = _HOLDS.updater(_HOLD_SPECS)
list_holds = _HOLDS.child_lister(get_section, "section_id", "held_on", HOLD_STATUSES)


def _reserved_seats(conn: Conn, section_id: int, performance_id: int) -> int:
    reserved_rows = query_dicts(
        conn,
        """
        SELECT COALESCE(SUM(seats), 0) AS reserved
        FROM seat_holds
        WHERE section_id = ? AND performance_id = ?
          AND status IN ('held', 'confirmed')
        """,
        (section_id, performance_id),
    )
    return int(reserved_rows[0]["reserved"])
