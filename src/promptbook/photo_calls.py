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
