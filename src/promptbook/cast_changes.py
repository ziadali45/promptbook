"""Cast changes: understudies and covers going on.

When the announced principal cannot play, the change
is recorded against the performance, role, and person
who actually went on — the archive and the payroll
both need the true cast, not the printed one.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.performances import get_performance
from promptbook.roles import get_role
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date

STATUSES = ("announced", "played", "withdrawn")


@dataclass(frozen=True)
class CastChange(TimestampedRecord):
    performance_id: int
    role_id: int
    person_id: int
    reason: str
    announced_on: str
    status: str
    notes: str


_CHANGES = Family("cast_changes", CastChange, "cast_change")
get_cast_change = _CHANGES.get
list_cast_changes = _CHANGES.child_lister(
    get_performance, "performance_id", "announced_on", status_choices=STATUSES
)


def announce_cast_change(
    conn: Conn,
    performance_id: int,
    role_id: int,
    person_id: int,
    *,
    actor: str,
    announced_on: str,
    reason: str = "",
    now: Stamp = None,
) -> CastChange:
    """Announce that a cover goes on for one performance."""
    performance = get_performance(conn, performance_id)
    role = get_role(conn, role_id)
    get_person(conn, person_id)
    if role.production_id != performance.production_id:
        raise conflict("role_wrong_production", "role belongs to another production")
    duplicate = conn.execute(
        """
        SELECT id FROM cast_changes
        WHERE performance_id = ? AND role_id = ? AND status != 'withdrawn'
        """,
        (performance_id, role_id),
    ).fetchone()
    if duplicate is not None:
        raise conflict("cast_change_exists", "this role already has a cast change")
    return _CHANGES.create(
        conn,
        {
            "performance_id": performance_id,
            "role_id": role_id,
            "person_id": person_id,
            "reason": reason.strip(),
            "announced_on": parse_date("announced_on", announced_on).isoformat(),
            "status": "announced",
            "notes": "",
        },
        actor,
        now,
    )


def cover_appearances(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Go-ons per cover for one production, most first.

    Frequent go-ons mean the cover fee belongs in the
    budget, not in surprises at settlement.
    """
    return query_dicts(
        conn,
        """
        SELECT pe.name, COUNT(*) AS appearances,
               COUNT(DISTINCT c.role_id) AS roles_covered
        FROM cast_changes c
        JOIN performances p ON p.id = c.performance_id
        JOIN people pe ON pe.id = c.person_id
        WHERE p.production_id = ? AND c.status != 'withdrawn'
        GROUP BY pe.id, pe.name
        ORDER BY appearances DESC, pe.name
        """,
        (production_id,),
    )


def settle_cast_change(
    conn: Conn,
    change_id: int,
    *,
    actor: str,
    played: bool,
    now: Stamp = None,
) -> CastChange:
    """Mark an announced change played or withdrawn.

    Withdrawn changes free the role for a fresh
    announcement; played ones are the archive record.
    """
    change = get_cast_change(conn, change_id)
    if change.status != "announced":
        raise conflict("cast_change_settled", "cast change is already settled")
    return _CHANGES.update(
        conn,
        change_id,
        {"status": "played" if played else "withdrawn"},
        actor,
        now,
    )
