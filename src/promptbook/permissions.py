"""Actor roles and segregation of duties.

Roles are explicit grants, never inferred. An actor
cannot grant themselves a role, and the person who
created a record cannot be the one who approves it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.store import Conn, Stamp, mutation, query_dicts, update_row
from promptbook.validation import FieldSpec, clean_fields, require_present

ROLES = ("admin", "finance", "box_office", "technical", "marketing", "viewer")


@dataclass(frozen=True)
class ActorRole(TimestampedRecord):
    actor: str
    role: str
    granted_by: str
    active: int
    notes: str


_ROLES = Family("actor_roles", ActorRole, "actor_role")
_ROLE_SPECS: dict[str, FieldSpec] = {
    "actor": ("text", 80),
    "role": ("choice", ROLES),
    "notes": ("optional_text", 500),
}
get_actor_role = _ROLES.get
list_actor_roles = _ROLES.lister("actor")
update_actor_role = _ROLES.updater(_ROLE_SPECS)
set_actor_role_active = _ROLES.active
