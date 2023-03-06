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

from promptbook.family import Family, TimestampedRecord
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

create_venue = _VENUES.creator(
    _SPECS, "code", "name", defaults={"capacity": 0}, unique_field="code"
)
get_venue = _VENUES.get
list_venues = _VENUES.lister("code")
update_venue = _VENUES.updater(_SPECS, unique_field="code")
set_venue_active = _VENUES.active


def capacity_summary(conn: Conn) -> list[dict[str, object]]:
    return query_dicts(
        conn,
        """
        SELECT city, COUNT(*) AS venues,
               COALESCE(SUM(capacity), 0) AS capacity
        FROM venues WHERE active = 1
        GROUP BY city ORDER BY capacity DESC, city
        """,
    )


def venues_fitting(
    conn: Conn, *, min_capacity: int, min_width_cm: int = 0
) -> list[dict[str, object]]:
    """Active venues that can seat and stage a production."""
    return query_dicts(
        conn,
        """
        SELECT id AS venue_id, code, name, city, capacity,
               stage_width_cm, stage_depth_cm, hire_cost_cents
        FROM venues
        WHERE active = 1 AND capacity >= ?
          AND COALESCE(stage_width_cm, 0) >= ?
        ORDER BY capacity, code
        """,
        (min_capacity, min_width_cm),
    )
