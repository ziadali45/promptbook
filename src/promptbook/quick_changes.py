"""Quick changes: costume swaps against the clock.

Each planned change names the actor, the costumes, the
scene, the seconds allowed, and the dresser waiting in
the wings; tight changes are rehearsed first.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import count_status
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, query_dicts

STATUSES = ("planned", "rehearsed", "cut")


@dataclass(frozen=True)
class QuickChange(TimestampedRecord):
    production_id: int
    person_id: int
    from_costume: str
    to_costume: str
    scene_ref: str
    allowed_seconds: int
    dresser: str
    status: str
    notes: str


_CHANGES = Family("quick_changes", QuickChange, "quick_change")
get_quick_change = _CHANGES.get
list_quick_changes = _CHANGES.child_lister(
    get_production, "production_id", "allowed_seconds", status_choices=STATUSES
)


def plan_quick_change(
    conn: Conn,
    production_id: int,
    person_id: int,
    *,
    actor: str,
    from_costume: str,
    to_costume: str,
    scene_ref: str = "",
    allowed_seconds: int = 60,
    dresser: str = "",
    now: Stamp = None,
) -> QuickChange:
    """Plan one quick change for an actor in a production."""
    get_production(conn, production_id)
    get_person(conn, person_id)
    if not from_costume.strip() or not to_costume.strip():
        raise validation("quick_change_costumes", "both costumes are required")
    if from_costume.strip().lower() == to_costume.strip().lower():
        raise conflict("quick_change_same", "costumes must differ")
    if allowed_seconds <= 0:
        raise conflict("quick_change_seconds", "allowed seconds must be positive")
    return _CHANGES.create(
        conn,
        {
            "production_id": production_id,
            "person_id": person_id,
            "from_costume": from_costume.strip(),
            "to_costume": to_costume.strip(),
            "scene_ref": scene_ref.strip(),
            "allowed_seconds": allowed_seconds,
            "dresser": dresser.strip(),
            "status": "planned",
        },
        actor,
        now,
    )


def quick_change_summary(conn: Conn, production_id: int) -> dict[str, Any]:
    """Planned changes, tightest allowance, dressers needed."""
    change_rows = query_dicts(
        conn,
        """
        SELECT allowed_seconds, dresser, status, person_id
        FROM quick_changes
        WHERE production_id = ? AND status != 'cut'
        """,
        (production_id,),
    )
    tight = [row for row in change_rows if int(row["allowed_seconds"]) < 45]
    return {
        "production_id": production_id,
        "changes": len(change_rows),
        "tight_changes": len(tight),
        "tightest_seconds": (
            min(int(row["allowed_seconds"]) for row in change_rows) if change_rows else 0
        ),
        "actors": len({int(row["person_id"]) for row in change_rows}),
        "dressers": len(
            {str(row["dresser"]) for row in change_rows if str(row["dresser"]).strip()}
        ),
        "unassigned": sum(1 for row in change_rows if not str(row["dresser"]).strip()),
        "rehearsed": count_status(change_rows, "rehearsed"),
    }
