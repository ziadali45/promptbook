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


def place_hold(
    conn: Conn,
    section_id: int,
    *,
    actor: str,
    performance_id: int,
    held_on: str,
    expires_on: str | None = None,
    now: Stamp = None,
    **values: Any,
) -> SeatHold:
    """Hold seats, refusing holds past section capacity."""
    hold_values = clean_fields(values, _HOLD_SPECS, partial=False)
    require_present(hold_values, "seat_hold", "holder")
    held_day = parse_date("held_on", held_on)
    expiry_day = parse_date("expires_on", expires_on) if expires_on else None
    if expiry_day is not None and expiry_day < held_day:
        raise conflict("hold_window_invalid", "a hold cannot expire before it is held")
    wanted = hold_values.get("seats") or 1
    with mutation(conn, actor, now):
        section = get_section(conn, section_id)
        performance = get_performance(conn, performance_id)
        if performance.venue_id != section.venue_id:
            raise conflict(
                "hold_venue_mismatch",
                "the performance is not in this section's venue",
            )
        if not section.active:
            raise conflict("section_inactive", f"section {section.code} is inactive")
        if _reserved_seats(conn, section_id, performance_id) + wanted > section.capacity:
            raise conflict(
                "section_overheld",
                "held and confirmed seats would pass section capacity",
            )
        hold_row = {
            **hold_values,
            "section_id": section_id,
            "performance_id": performance_id,
            "seats": wanted,
            "held_on": held_day.isoformat(),
            "expires_on": expiry_day.isoformat() if expiry_day else None,
            "status": "held",
        }
        return _HOLDS.create(conn, hold_row, actor, now)


def _hold_guard(conn: Conn, hold: SeatHold, target: str, extra: dict[str, Any]) -> None:
    if target != "held" or hold.status == "held":
        return
    section = get_section(conn, hold.section_id)
    reserved_now = _reserved_seats(conn, hold.section_id, hold.performance_id)
    if reserved_now + hold.seats > section.capacity:
        raise conflict(
            "section_overheld", "re-holding would pass section capacity"
        )


set_hold_status = status_setter(
    "seat_holds", "seat_hold", get_hold, HOLD_STATUSES, HOLD_TRANSITIONS,
    guard=_hold_guard,
)


def section_availability(conn: Conn, performance_id: int) -> list[dict[str, Any]]:
    """Capacity, reserved, and free seats per section."""
    get_performance(conn, performance_id)
    return query_dicts(
        conn,
        """
        SELECT s.id AS section_id, s.code, s.name, s.capacity,
               COALESCE(SUM(CASE WHEN h.status IN ('held', 'confirmed')
                            THEN h.seats ELSE 0 END), 0) AS reserved,
               s.capacity - COALESCE(SUM(
                   CASE WHEN h.status IN ('held', 'confirmed')
                        THEN h.seats ELSE 0 END), 0) AS free
        FROM seat_sections s
        JOIN performances p ON p.venue_id = s.venue_id AND p.id = ?
        LEFT JOIN seat_holds h
          ON h.section_id = s.id AND h.performance_id = p.id
        WHERE s.active = 1
        GROUP BY s.id, s.code, s.name, s.capacity
        ORDER BY s.code
        """,
        (performance_id,),
    )


def holds_expiring(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Held seats whose hold expiry has arrived."""
    hold_day = as_of_day(as_of)
    return query_dicts(
        conn,
        """
        SELECT h.id AS hold_id, s.code AS section_code, h.holder,
               h.seats, h.held_on, h.expires_on,
               CAST(julianday(?) - julianday(h.expires_on)
                    AS INTEGER) AS days_past_expiry
        FROM seat_holds h
        JOIN seat_sections s ON s.id = h.section_id
        WHERE h.status = 'held' AND h.expires_on IS NOT NULL
          AND h.expires_on <= ?
        ORDER BY h.expires_on, s.code, h.id
        """,
        (hold_day, hold_day),
    )
