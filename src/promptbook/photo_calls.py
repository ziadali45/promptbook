"""Production photo calls: publicity stills, planned scenes.

Scenes planned against scenes shot shows whether the
photographer got the production; a call cannot complete
with no scenes shot at all.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date

PHOTO_STATUSES = ("planned", "shot", "cancelled")


@dataclass(frozen=True)
class PhotoCall(TimestampedRecord):
    production_id: int
    called_on: str
    photographer: str
    scenes_planned: int
    scenes_shot: int
    status: str
    notes: str


_CALLS = Family("production_photo_calls", PhotoCall, "photo_call")
get_photo_call = _CALLS.get
list_photo_calls = _CALLS.child_lister(
    get_production, "production_id", "called_on", status_choices=PHOTO_STATUSES
)


def plan_photo_call(
    conn: Conn,
    production_id: int,
    *,
    actor: str,
    called_on: str,
    photographer: str = "",
    scenes_planned: int = 0,
    now: Stamp = None,
) -> PhotoCall:
    """Plan a publicity photo call for a production."""
    production = get_production(conn, production_id)
    if scenes_planned < 1:
        raise validation("photo_scenes", "plan at least one scene")
    return _CALLS.create(
        conn,
        {
            "production_id": production.id,
            "called_on": parse_date("called_on", called_on).isoformat(),
            "photographer": photographer.strip(),
            "scenes_planned": scenes_planned,
            "status": "planned",
        },
        actor,
        now,
    )


def complete_photo_call(
    conn: Conn,
    call_id: int,
    *,
    actor: str,
    scenes_shot: int,
    now: Stamp = None,
) -> PhotoCall:
    """Complete a photo call with its scenes shot."""
    call = get_photo_call(conn, call_id)
    if call.status != "planned":
        raise conflict("photo_closed", "photo call is not planned")
    if scenes_shot < 1:
        raise conflict("photo_empty", "a photo call must shoot something")
    return _CALLS.update(
        conn,
        call_id,
        {"scenes_shot": scenes_shot, "status": "shot"},
        actor,
        now,
    )


def photo_call_summary(conn: Conn, production_id: int) -> dict[str, Any]:
    """Planned against shot scenes for a production."""
    photo_rows = query_dicts(
        conn,
        "SELECT scenes_planned, scenes_shot, status, photographer"
        " FROM production_photo_calls WHERE production_id = ?",
        (production_id,),
    )
    planned = sum(int(row["scenes_planned"]) for row in photo_rows)
    shot = sum(int(row["scenes_shot"]) for row in photo_rows)
    return {
        "production_id": production_id,
        "photo_calls": len(photo_rows),
        "scenes_planned": planned,
        "scenes_shot": shot,
        "coverage_bp": share_bp(shot, planned),
        "photographers": len(
            {str(row["photographer"]) for row in photo_rows if row["photographer"]}
        ),
    }
