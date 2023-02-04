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
from promptbook.productions import get_production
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


def _check_acceptable(conn: Conn, casting: Casting) -> None:
    role = get_role(conn, casting.role_id)
    if not casting.is_cover:
        rival = conn.execute(
            """
            SELECT id FROM castings
            WHERE role_id = ? AND status = 'accepted'
              AND is_cover = 0 AND id != ?
            """,
            (casting.role_id, casting.id),
        ).fetchone()
        if rival is not None:
            raise conflict(
                "role_already_cast", "role already has an accepted casting"
            )
    if role.kind == "principal" and not casting.is_cover:
        other = conn.execute(
            """
            SELECT c.id FROM castings c
            JOIN roles r ON r.id = c.role_id
            WHERE c.person_id = ? AND c.status = 'accepted'
              AND c.is_cover = 0 AND r.kind = 'principal'
              AND r.production_id = ? AND c.id != ?
            """,
            (casting.person_id, role.production_id, casting.id),
        ).fetchone()
        if other is not None:
            raise conflict(
                "person_double_cast",
                "person already holds a principal role in this production",
            )


def set_casting_status(
    conn: Conn,
    casting_id: int,
    *,
    actor: str,
    status: str,
    now: Stamp = None,
) -> Casting:
    casting = get_casting(conn, casting_id)
    if status not in STATUSES:
        raise conflict("casting_status_invalid", f"unknown casting status {status}")
    if status not in _TRANSITIONS[casting.status]:
        raise conflict(
            "casting_transition_invalid",
            f"casting cannot move {casting.status} to {status}",
        )
    if status == "accepted":
        _check_acceptable(conn, casting)
    with mutation(conn, actor, now) as (_actor, stamp):
        update_row(
            conn, "castings", casting_id, {"status": status, "updated_at": stamp}
        )
        audit_event(
            conn, _actor, stamp, "casting.status", "casting", casting_id, status
        )
    return get_casting(conn, casting_id)


def update_casting(
    conn: Conn,
    casting_id: int,
    *,
    actor: str,
    now: Stamp = None,
    **values: Any,
) -> Casting:
    cleaned = clean_fields(values, _SPECS, partial=True)
    return _CASTINGS.update(conn, casting_id, cleaned, actor, now)


def casting_board(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Every active role with its accepted casting, if any."""
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT r.id AS role_id, r.code AS role_code, r.name AS role_name,
               r.kind, r.billing_order,
               c.id AS casting_id, p.code AS person_code,
               p.name AS person_name, c.is_cover, c.fee_cents
        FROM roles r
        LEFT JOIN castings c
          ON c.role_id = r.id AND c.status = 'accepted'
        LEFT JOIN people p ON p.id = c.person_id
        WHERE r.production_id = ? AND r.active = 1
        ORDER BY r.billing_order, r.code, c.is_cover, p.name
        """,
        (production_id,),
    )


def uncast_roles(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT r.id AS role_id, r.code, r.name, r.kind, r.billing_order
        FROM roles r
        WHERE r.production_id = ? AND r.active = 1
          AND NOT EXISTS (
              SELECT 1 FROM castings c
              WHERE c.role_id = r.id AND c.status = 'accepted'
                AND c.is_cover = 0)
        ORDER BY r.billing_order, r.code
        """,
        (production_id,),
    )


def person_commitments(conn: Conn, person_id: int) -> list[dict[str, Any]]:
    get_person(conn, person_id)
    return query_dicts(
        conn,
        """
        SELECT c.id AS casting_id, c.status, c.is_cover, c.fee_cents,
               r.code AS role_code, r.name AS role_name, r.kind,
               p.code AS production_code, p.title AS production_title,
               p.status AS production_status,
               p.opens_on, p.closes_on
        FROM castings c
        JOIN roles r ON r.id = c.role_id
        JOIN productions p ON p.id = r.production_id
        WHERE c.person_id = ?
        ORDER BY p.opens_on, p.code, r.billing_order
        """,
        (person_id,),
    )


def casting_summary(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT c.status, COUNT(*) AS castings,
               COALESCE(SUM(c.fee_cents), 0) AS fee_cents
        FROM castings c
        JOIN roles r ON r.id = c.role_id
        WHERE r.production_id = ?
        GROUP BY c.status ORDER BY c.status
        """,
        (production_id,),
    )
