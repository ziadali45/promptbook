"""Access bookings: wheelchair, captioned, signed, relaxed.

Companion seats count against house capacity alongside
access seats, and companions cannot outnumber the access
seats they accompany.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.audience import get_patron, seats_taken
from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

ACCESS_KINDS = ("wheelchair", "captioned", "audio_described", "relaxed", "signed")
ACCESS_STATUSES = ("requested", "confirmed", "cancelled")
ACCESS_TRANSITIONS = {
    "requested": ("confirmed", "cancelled"),
    "confirmed": ("cancelled",),
    "cancelled": (),
}


@dataclass(frozen=True)
class AccessBooking(TimestampedRecord):
    performance_id: int
    patron_id: int | None
    kind: str
    seats: int
    companion_seats: int
    status: str
    notes: str


_ACCESS = Family("access_bookings", AccessBooking, "access_booking")
_ACCESS_SPECS: dict[str, FieldSpec] = {
    "kind": ("choice", ACCESS_KINDS),
    "seats": ("int", (1, 1000, False)),
    "companion_seats": ("int", (0, 1000, False)),
    "notes": ("optional_text", 500),
}
get_access_booking = _ACCESS.get
update_access_booking = _ACCESS.updater(_ACCESS_SPECS)
list_access_bookings = _ACCESS.child_lister(
    get_performance, "performance_id", "id", status_choices=ACCESS_STATUSES
)
set_access_booking_status = status_setter(
    "access_bookings",
    "access_booking",
    get_access_booking,
    ACCESS_STATUSES,
    ACCESS_TRANSITIONS,
)


def create_access_booking(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    patron_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> AccessBooking:
    performance = get_performance(conn, performance_id)
    if performance.status in ("cancelled", "completed"):
        raise conflict("performance_closed", "that performance takes no access bookings")
    if patron_id is not None:
        get_patron(conn, patron_id)
    cleaned = clean_fields(values, _ACCESS_SPECS, partial=False)
    require_present(cleaned, "access_booking", "kind")
    seats = cleaned.get("seats") or 1
    companions = cleaned.get("companion_seats") or 0
    if companions > seats:
        raise conflict("access_companions", "companion seats cannot outnumber access seats")
    if seats_taken(conn, performance_id) + seats + companions > performance.capacity:
        raise conflict("access_over_capacity", "access seats exceed remaining capacity")
    row = {
        **cleaned,
        "performance_id": performance_id,
        "patron_id": patron_id,
        "seats": seats,
        "companion_seats": companions,
        "status": "requested",
    }
    return _ACCESS.create(conn, row, actor, now)
