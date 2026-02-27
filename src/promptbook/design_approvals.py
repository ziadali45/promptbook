"""Design approvals: sign-off per design area.

Set, costume, lighting, sound, and projection each
need an explicit approval with its budget before build
starts; missing areas are the production meeting list.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date
from promptbook.validation import clean_value

AREAS = ("set", "costume", "lighting", "sound", "projection", "props")
STATUSES = ("approved", "revised", "withdrawn")


@dataclass(frozen=True)
class DesignApproval(TimestampedRecord):
    production_id: int
    area: str
    approved_by: str
    approved_on: str
    budget_cents: int
    status: str
    notes: str


_APPROVALS = Family("design_approvals", DesignApproval, "design_approval")
get_design_approval = _APPROVALS.get
list_design_approvals = _APPROVALS.child_lister(
    get_production, "production_id", "area", status_choices=STATUSES
)

_MONEY = ("money_cents", (0, 2_000_000_000, True))


def approve_design(
    conn: Conn,
    production_id: int,
    *,
    actor: str,
    area: str,
    approved_on: str,
    approved_by: str = "",
    budget_cents: Any = 0,
    now: Stamp = None,
) -> DesignApproval:
    """Approve one design area, once while it stands."""
    get_production(conn, production_id)
    if area not in AREAS:
        raise validation("design_area", "unknown design area")
    standing = conn.execute(
        """
        SELECT id FROM design_approvals
        WHERE production_id = ? AND area = ? AND status = 'approved'
        """,
        (production_id, area),
    ).fetchone()
    if standing is not None:
        raise conflict("design_already_approved", "area already has a standing approval")
    return _APPROVALS.create(
        conn,
        {
            "production_id": production_id,
            "area": area,
            "approved_by": approved_by.strip() or actor,
            "approved_on": parse_date("approved_on", approved_on).isoformat(),
            "budget_cents": int(clean_value("budget_cents", budget_cents, _MONEY)),
            "status": "approved",
            "notes": "",
        },
        actor,
        now,
    )


def design_approval_summary(conn: Conn, production_id: int) -> dict[str, Any]:
    """Approved areas, missing areas, and approved budget."""
    rows = query_dicts(
        conn,
        """
        SELECT area, budget_cents, status
        FROM design_approvals
        WHERE production_id = ?
        """,
        (production_id,),
    )
    approved = [row for row in rows if row["status"] == "approved"]
    approved_areas = sorted({str(row["area"]) for row in approved})
    return {
        "production_id": production_id,
        "approved_areas": approved_areas,
        "missing_areas": [area for area in AREAS if area not in approved_areas],
        "approved_count": len(approved_areas),
        "area_count": len(AREAS),
        "complete_bp": int(len(approved_areas) * 10000 / len(AREAS)),
        "budget_cents": sum(int(row["budget_cents"]) for row in approved),
    }
