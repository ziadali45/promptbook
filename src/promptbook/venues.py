"""Venues: where productions rehearse and perform.

A venue carries its capacity and stage dimensions so
performances can snapshot capacity and touring advances
can check whether a set fits. Bookings reserve a venue
for a time window; blackouts mark dates it cannot be
used at all. Overlapping confirmed bookings and bookings
inside a blackout are refused.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.record import Family, TimestampedRecord
from promptbook.store import Conn, query_dicts
from promptbook.validation import FieldSpec

PURPOSES = ("performance", "rehearsal", "tech", "get_in", "get_out", "other")
BOOKING_STATUSES = ("tentative", "confirmed", "cancelled")


@dataclass(frozen=True)
class Venue(TimestampedRecord):
    code: str
    name: str
    city: str
    address: str
    capacity: int
    stage_width_cm: int | None
    stage_depth_cm: int | None
    hire_cost_cents: int | None
    contact_name: str
    contact_email: str
    contact_phone: str
    access_notes: str
    notes: str
    active: int


_VENUES = Family("venues", Venue, "venue")
_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 160),
    "city": ("optional_text", 120),
    "address": ("optional_text", 300),
    "capacity": ("int", (0, 100000, False)),
    "stage_width_cm": ("int", (1, 10000, False)),
    "stage_depth_cm": ("int", (1, 10000, False)),
    "hire_cost_cents": ("money_cents", (0, 100_000_000, False)),
    "contact_name": ("optional_text", 120),
    "contact_email": ("optional_text", 160),
    "contact_phone": ("optional_text", 40),
    "access_notes": ("optional_text", 500),
    "notes": ("optional_text", 500),
}
