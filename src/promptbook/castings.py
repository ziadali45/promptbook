"""Castings: people assigned to roles, with cover rules.

A casting starts as an offer. Accepting a non-cover
casting requires the role to have no other accepted
non-cover casting, and a person may hold only one
accepted principal role per production. Covers may be
accepted alongside a principal; that is their purpose.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.people import get_person
from promptbook.record import Family, TimestampedRecord
from promptbook.roles import get_role
from promptbook.store import Conn, Stamp, audit_event, mutation, query_dicts, update_row
from promptbook.validation import FieldSpec, clean_fields

STATUSES = ("offered", "accepted", "declined", "withdrawn")
_TRANSITIONS = {
    "offered": ("accepted", "declined", "withdrawn"),
    "accepted": ("withdrawn",),
    "declined": (),
    "withdrawn": (),
}


@dataclass(frozen=True)
class Casting(TimestampedRecord):
    role_id: int
    person_id: int
    status: str
    is_cover: int
    fee_cents: int | None
    notes: str


_CASTINGS = Family("castings", Casting, "casting")
_SPECS: dict[str, FieldSpec] = {
    "is_cover": ("flag", None),
    "fee_cents": ("money_cents", (0, 100_000_000, False)),
    "notes": ("optional_text", 500),
}

get_casting = _CASTINGS.get
list_castings = _CASTINGS.child_lister(
    get_role, "role_id", "id", status_choices=STATUSES
)
