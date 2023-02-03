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


def create_casting(
    conn: Conn,
    role_id: int,
    person_id: int,
    *,
    actor: str,
    now: Stamp = None,
    **values: Any,
) -> Casting:
    role = get_role(conn, role_id)
    person = get_person(conn, person_id)
    if not role.active:
        raise conflict("role_inactive", "an inactive role takes no castings")
    if not person.active:
        raise conflict("person_inactive", "an inactive person cannot be cast")
    cleaned = clean_fields(values, _SPECS, partial=False)
    duplicate = conn.execute(
        """
        SELECT id FROM castings
        WHERE role_id = ? AND person_id = ?
          AND status IN ('offered', 'accepted')
        """,
        (role_id, person_id),
    ).fetchone()
    if duplicate is not None:
        raise conflict(
            "casting_exists", "person already has a live casting for this role"
        )
    row = {
        **cleaned,
        "role_id": role_id,
        "person_id": person_id,
        "status": "offered",
        "is_cover": int(cleaned.get("is_cover") or 0),
    }
    return _CASTINGS.create(conn, row, actor, now)
