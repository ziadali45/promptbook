"""Roles: the parts a production must cast.

A role belongs to one production and carries a billing
order for programmes and casting boards. Role codes are
unique inside their production, so two productions may
both have a ``LEAD`` without colliding.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.productions import get_production
from promptbook.record import Family, TimestampedRecord
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.validation import FieldSpec, clean_fields, require_present

KINDS = ("principal", "supporting", "ensemble", "understudy_track", "crew")


@dataclass(frozen=True)
class Role(TimestampedRecord):
    production_id: int
    code: str
    name: str
    kind: str
    billing_order: int
    description: str
    notes: str
    active: int


_ROLES = Family("roles", Role, "role")
_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 120),
    "kind": ("choice", KINDS),
    "billing_order": ("int", (1, 999, False)),
    "description": ("optional_text", 500),
    "notes": ("optional_text", 500),
}

get_role = _ROLES.get
list_roles = _ROLES.child_lister(get_production, "production_id", "billing_order")
set_role_active = _ROLES.active


def _scope(role: Role) -> dict[str, Any]:
    return {"production_id": role.production_id}


update_role = _ROLES.updater(_SPECS, unique_field="code", unique_scope=_scope)


def create_role(
    conn: Conn,
    production_id: int,
    *,
    actor: str,
    now: Stamp = None,
    **values: Any,
) -> Role:
    production = get_production(conn, production_id)
    if not production.active or production.status == "closed":
        raise conflict(
            "production_closed", "a closed production takes no new roles"
        )
    cleaned = clean_fields(values, _SPECS, partial=False)
    require_present(cleaned, "role", "code", "name")
    if cleaned.get("kind") is None:
        cleaned["kind"] = "supporting"
    if cleaned.get("billing_order") is None:
        cleaned["billing_order"] = 100
    row = {**cleaned, "production_id": production_id, "active": 1}
    return _ROLES.create(
        conn,
        row,
        actor,
        now,
        unique_field="code",
        unique_scope={"production_id": production_id},
    )


def role_summary(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT kind, COUNT(*) AS roles FROM roles
        WHERE production_id = ? AND active = 1
        GROUP BY kind ORDER BY roles DESC, kind
        """,
        (production_id,),
    )
