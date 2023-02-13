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
