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
    "subject": ("text", 80),
    "role": ("choice", ROLES),
    "notes": ("optional_text", 500),
}
get_actor_role = _ROLES.get
list_actor_roles = _ROLES.lister("actor")
update_actor_role = _ROLES.updater(
    {"role": ("choice", ROLES), "notes": ("optional_text", 500)}
)
set_actor_role_active = _ROLES.active


def grant_role(
    conn: Conn,
    *,
    actor: str,
    now: Stamp = None,
    **values: Any,
) -> ActorRole:
    cleaned = clean_fields(values, _ROLE_SPECS, partial=False)
    require_present(cleaned, "actor_role", "subject", "role")
    subject = str(cleaned.pop("subject"))
    if subject == actor:
        raise conflict("role_self_grant", "an actor cannot grant themselves a role")
    existing = conn.execute(
        "SELECT id, active FROM actor_roles WHERE actor = ? AND role = ?",
        (subject, cleaned["role"]),
    ).fetchone()
    if existing is not None and existing[1]:
        raise conflict("role_exists", "that actor already holds the role")
    if existing is not None:
        with mutation(conn, actor, now) as (_who, stamp):
            update_row(
                conn,
                "actor_roles",
                int(existing[0]),
                {"active": 1, "granted_by": actor, "updated_at": stamp},
            )
        return get_actor_role(conn, int(existing[0]))
    row = {**cleaned, "actor": subject, "granted_by": actor, "active": 1}
    return _ROLES.create(conn, row, actor, now)


def roles_for(conn: Conn, actor: str) -> list[str]:
    rows = query_dicts(
        conn,
        "SELECT role FROM actor_roles WHERE actor = ? AND active = 1"
        " ORDER BY role",
        (actor,),
    )
    return [str(row["role"]) for row in rows]


def require_role(conn: Conn, actor: str, role: str) -> None:
    if role not in ROLES:
        raise validation("role_invalid", f"role must be one of {ROLES}")
    held = roles_for(conn, actor)
    if role not in held and "admin" not in held:
        raise conflict("role_required", f"{actor} does not hold the {role} role")


def check_segregation(creator: str, approver: str) -> None:
    """The creator of a record never approves their own work."""
    if not creator.strip() or not approver.strip():
        raise validation("actor_required", "creator and approver are named")
    if creator.strip() == approver.strip():
        raise conflict(
            "segregation_of_duties", "the creator cannot approve their own record"
        )


def role_holders(conn: Conn) -> list[dict[str, Any]]:
    return query_dicts(
        conn,
        """
        SELECT role, COUNT(*) AS holders,
               GROUP_CONCAT(actor, ', ') AS actors
        FROM actor_roles
        WHERE active = 1
        GROUP BY role
        ORDER BY role
        """,
        (),
    )
