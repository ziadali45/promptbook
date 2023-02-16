"""Venue bookings and blackouts, with overlap guards."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.productions import get_production
from promptbook.record import Family, TimestampedRecord
from promptbook.store import Conn, Stamp, audit_event, mutation, query_dicts, update_row
from promptbook.timeutil import parse_date, parse_time, parse_window
from promptbook.validation import FieldSpec, clean_fields
from promptbook.venues import BOOKING_STATUSES, PURPOSES, get_venue


@dataclass(frozen=True)
class VenueBooking(TimestampedRecord):
    venue_id: int
    production_id: int | None
    booking_on: str
    starts_at: str
    ends_at: str
    purpose: str
    status: str
    notes: str


@dataclass(frozen=True)
class VenueBlackout(TimestampedRecord):
    venue_id: int
    starts_on: str
    ends_on: str
    reason: str


_BOOKINGS = Family("venue_bookings", VenueBooking, "venue_booking")
_BLACKOUTS = Family("venue_blackouts", VenueBlackout, "venue_blackout")
_SPECS: dict[str, FieldSpec] = {
    "purpose": ("choice", PURPOSES),
    "status": ("choice", BOOKING_STATUSES),
    "notes": ("optional_text", 500),
}

get_booking = _BOOKINGS.get
list_bookings = _BOOKINGS.child_lister(
    get_venue, "venue_id", "booking_on", status_choices=BOOKING_STATUSES
)
list_blackouts = _BLACKOUTS.child_lister(get_venue, "venue_id", "starts_on")


def _check_window(
    conn: Conn, venue_id: int, day: str, start: str, end: str
) -> None:
    blackout = conn.execute(
        """
        SELECT id FROM venue_blackouts
        WHERE venue_id = ? AND starts_on <= ? AND ends_on >= ?
        """,
        (venue_id, day, day),
    ).fetchone()
    if blackout is not None:
        raise conflict("venue_blackout", "venue is blacked out on that date")
    overlap = conn.execute(
        """
        SELECT id FROM venue_bookings
        WHERE venue_id = ? AND booking_on = ?
          AND status = 'confirmed'
          AND starts_at < ? AND ends_at > ?
        """,
        (venue_id, day, end, start),
    ).fetchone()
    if overlap is not None:
        raise conflict(
            "venue_booking_overlap", "venue already booked for that window"
        )


def book_venue(
    conn: Conn,
    venue_id: int,
    *,
    actor: str,
    booking_on: str,
    starts_at: str,
    ends_at: str,
    production_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> VenueBooking:
    venue = get_venue(conn, venue_id)
    if not venue.active:
        raise conflict("venue_inactive", "an inactive venue takes no bookings")
    if production_id is not None:
        get_production(conn, production_id)
    cleaned = clean_fields(values, _SPECS, partial=False)
    day = parse_date("booking_on", booking_on).isoformat()
    start = parse_time("starts_at", starts_at)
    end = parse_time("ends_at", ends_at)
    if end <= start:
        raise conflict(
            "venue_booking_times_inverted", "ends_at must follow starts_at"
        )
    status = cleaned.get("status") or "confirmed"
    if status == "confirmed":
        _check_window(conn, venue_id, day, start, end)
    row = {
        **cleaned,
        "venue_id": venue_id,
        "production_id": production_id,
        "booking_on": day,
        "starts_at": start,
        "ends_at": end,
        "purpose": cleaned.get("purpose") or "performance",
        "status": status,
    }
    return _BOOKINGS.create(conn, row, actor, now)
