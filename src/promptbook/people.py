"""People: actors, crew, creatives, and front of house."""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.reporting import grouped_count
from promptbook.store import Conn
from promptbook.validation import FieldSpec

KINDS = (
    "actor",
    "director",
    "stage_manager",
    "designer",
    "technician",
    "musician",
    "front_of_house",
    "producer",
    "other",
)


@dataclass(frozen=True)
class Person(TimestampedRecord):
    code: str
    name: str
    kind: str
    email: str
    phone: str
    notes: str
    active: int


_PEOPLE = Family("people", Person, "person")
_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 120),
    "kind": ("choice", KINDS),
    "email": ("optional_text", 160),
    "phone": ("optional_text", 40),
    "notes": ("optional_text", 500),
}

# fmt: off
create_person = _PEOPLE.creator(
    _SPECS, "code", "name", defaults={"kind": "actor"},
    unique_field="code")
get_person = _PEOPLE.get
list_people = _PEOPLE.lister("code", "kind", KINDS)
update_person = _PEOPLE.updater(_SPECS, unique_field="code")
set_person_active = _PEOPLE.active


def kind_summary(conn: Conn) -> list[dict[str, object]]:
    return grouped_count(conn, "people", "kind", "people")
# fmt: on
