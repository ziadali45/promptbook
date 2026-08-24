"""Follow spot assignments: operators per performance.

Each spot position has one operator while assigned, and
the target role is who they pick up on the cue sheet.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import count_status
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, query_dicts

STATUSES = ("assigned", "relieved", "cancelled")


@dataclass(frozen=True)
class FollowSpotAssignment(TimestampedRecord):
    performance_id: int
    operator_name: str
    position: str
    target_role: str
    status: str
    notes: str


_ASSIGNMENTS = Family("follow_spot_assignments", FollowSpotAssignment, "follow_spot_assignment")
get_follow_spot_assignment = _ASSIGNMENTS.get
list_follow_spot_assignments = _ASSIGNMENTS.child_lister(
    get_performance, "performance_id", "position", status_choices=STATUSES
)


def assign_follow_spot(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    operator_name: str,
    position: str = "",
    target_role: str = "",
    now: Stamp = None,
) -> FollowSpotAssignment:
    """Assign one operator to a follow spot position."""
    get_performance(conn, performance_id)
    if not operator_name.strip():
        raise validation("follow_spot_operator", "operator name is required")
    taken = conn.execute(
        """
        SELECT id FROM follow_spot_assignments
        WHERE performance_id = ? AND status = 'assigned'
          AND (lower(operator_name) = lower(?)
               OR (position = ? AND position != ''))
        """,
        (performance_id, operator_name.strip(), position.strip()),
    ).fetchone()
    if taken is not None:
        raise conflict("follow_spot_taken", "operator or position already assigned")
    return _ASSIGNMENTS.create(
        conn,
        {
            "performance_id": performance_id,
            "operator_name": operator_name.strip(),
            "position": position.strip(),
            "target_role": target_role.strip(),
            "status": "assigned",
        },
        actor,
        now,
    )


def follow_spot_summary(conn: Conn, performance_id: int) -> dict[str, Any]:
    """Assigned spots, positions covered, targets picked up."""
    spot_rows = query_dicts(
        conn,
        """
        SELECT operator_name, position, target_role, status
        FROM follow_spot_assignments
        WHERE performance_id = ? AND status != 'cancelled'
        """,
        (performance_id,),
    )
    assigned = [row for row in spot_rows if row["status"] == "assigned"]
    return {
        "performance_id": performance_id,
        "assigned": len(assigned),
        "operators": len({str(row["operator_name"]).lower() for row in assigned}),
        "positions": sorted(
            {str(row["position"]) for row in assigned if str(row["position"]).strip()}
        ),
        "targets": sorted(
            {str(row["target_role"]) for row in assigned if str(row["target_role"]).strip()}
        ),
        "without_position": sum(1 for row in assigned if not str(row["position"]).strip()),
        "relieved": count_status(spot_rows, "relieved"),
    }
