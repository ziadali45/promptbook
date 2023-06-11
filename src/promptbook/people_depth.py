"""People depth: availability, skills, contacts, training."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.store import Conn, Stamp
from promptbook.timeutil import parse_window
from promptbook.validation import FieldSpec, clean_fields

AVAILABILITY_KINDS = ("available", "unavailable", "preferred_off")


@dataclass(frozen=True)
class Availability(TimestampedRecord):
    person_id: int
    kind: str
    starts_on: str
    ends_on: str
    notes: str


_AVAILABILITY = Family("availability", Availability, "availability")
_AVAILABILITY_SPECS: dict[str, FieldSpec] = {
    "kind": ("choice", AVAILABILITY_KINDS),
    "notes": ("optional_text", 500),
}

get_availability = _AVAILABILITY.get
list_availability = _AVAILABILITY.child_lister(get_person, "person_id", "starts_on")
update_availability = _AVAILABILITY.updater(_AVAILABILITY_SPECS)



def create_availability(
    conn: Conn,
    person_id: int,
    *,
    actor: str,
    starts_on: str,
    ends_on: str,
    now: Stamp = None,
    **values: Any,
) -> Availability:
    get_person(conn, person_id)
    start, end = parse_window(starts_on, ends_on)
    cleaned = clean_fields(values, _AVAILABILITY_SPECS, partial=False)
    kind = cleaned.get("kind") or "unavailable"
    clash = conn.execute(
        """
        SELECT id FROM availability
        WHERE person_id = ? AND kind = ?
          AND starts_on <= ? AND ends_on >= ?
        """,
        (person_id, kind, end.isoformat(), start.isoformat()),
    ).fetchone()
    if clash is not None:
        raise conflict("availability_overlap", "an overlapping window of this kind exists")
    row = {
        **cleaned,
        "person_id": person_id,
        "kind": kind,
        "starts_on": start.isoformat(),
        "ends_on": end.isoformat(),
    }
    return _AVAILABILITY.create(conn, row, actor, now)
