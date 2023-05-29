"""Creative-team assignments and rights licences."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.productions import get_production
from promptbook.store import Conn, query_dicts
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec

RESPONSIBILITIES = (
    "director",
    "assistant_director",
    "stage_manager",
    "set_designer",
    "costume_designer",
    "lighting_designer",
    "sound_designer",
    "composer",
    "choreographer",
    "fight_director",
    "producer",
    "other",
)
STATUSES = ("engaged", "confirmed", "completed", "released")
TRANSITIONS = {
    "engaged": ("confirmed", "released"),
    "confirmed": ("completed", "released"),
    "completed": (),
    "released": ("engaged",),
}


@dataclass(frozen=True)
class Assignment(TimestampedRecord):
    production_id: int
    person_id: int
    responsibility: str
    fee_cents: int | None
    status: str
    starts_on: str | None
    ends_on: str | None
    notes: str


_ASSIGNMENTS = Family("production_assignments", Assignment, "assignment")
_SPECS: dict[str, FieldSpec] = {
    "responsibility": ("choice", RESPONSIBILITIES),
    "fee_cents": ("money_cents", (0, 2_000_000_000, False)),
    "notes": ("optional_text", 500),
}

get_assignment = _ASSIGNMENTS.get
list_assignments = _ASSIGNMENTS.child_lister(
    get_production, "production_id", "responsibility", status_choices=STATUSES
)
update_assignment = _ASSIGNMENTS.updater(_SPECS)
set_assignment_status = status_setter(
    "production_assignments", "assignment", get_assignment, STATUSES, TRANSITIONS
)

create_assignment = _ASSIGNMENTS.child_creator(
    get_production,
    "production_id",
    _SPECS,
    "responsibility",
    extra={"status": "engaged"},
    dates=("starts_on", "ends_on"),
    refs=(("person_id", get_person),),
    required_refs=("person_id",),
)


def creative_team(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Engaged and confirmed team members with their fees."""
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT a.id AS assignment_id, a.responsibility,
               p.code AS person_code, p.name AS person_name,
               a.fee_cents, a.status, a.starts_on, a.ends_on
        FROM production_assignments a
        JOIN people p ON p.id = a.person_id
        WHERE a.production_id = ?
          AND a.status IN ('engaged', 'confirmed')
        ORDER BY a.responsibility, p.name
        """,
        (production_id,),
    )
