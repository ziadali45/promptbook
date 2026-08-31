"""Stage door sign-ins: who is in the building.

Company members sign in per performance; anyone still
marked in the building after the half is the chase list.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import count_status
from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_time

STATUSES = ("in_building", "signed_out")


@dataclass(frozen=True)
class StageDoorSignin(TimestampedRecord):
    performance_id: int
    person_id: int
    signed_in_at: str
    signed_out_at: str | None
    status: str
    notes: str


_SIGNINS = Family("stage_door_signins", StageDoorSignin, "stage_door_signin")
get_stage_door_signin = _SIGNINS.get
list_stage_door_signins = _SIGNINS.child_lister(
    get_performance, "performance_id", "signed_in_at", status_choices=STATUSES
)


def sign_in_stage_door(
    conn: Conn,
    performance_id: int,
    person_id: int,
    *,
    actor: str,
    signed_in_at: str,
    now: Stamp = None,
) -> StageDoorSignin:
    """Sign one company member into the building."""
    get_performance(conn, performance_id)
    get_person(conn, person_id)
    inside = conn.execute(
        """
        SELECT id FROM stage_door_signins
        WHERE performance_id = ? AND person_id = ? AND status = 'in_building'
        """,
        (performance_id, person_id),
    ).fetchone()
    if inside is not None:
        raise conflict("stage_door_already_in", "person is already signed in")
    return _SIGNINS.create(
        conn,
        {
            "performance_id": performance_id,
            "person_id": person_id,
            "signed_in_at": parse_time("signed_in_at", signed_in_at),
            "signed_out_at": None,
            "status": "in_building",
        },
        actor,
        now,
    )


def sign_out_stage_door(
    conn: Conn,
    signin_id: int,
    *,
    actor: str,
    signed_out_at: str,
    now: Stamp = None,
) -> StageDoorSignin:
    """Sign one company member out of the building."""
    signin = get_stage_door_signin(conn, signin_id)
    if signin.status != "in_building":
        raise conflict("stage_door_already_out", "person is already signed out")
    out_at = parse_time("signed_out_at", signed_out_at)
    if out_at < signin.signed_in_at:
        raise conflict("stage_door_out_before_in", "sign-out precedes sign-in")
    return _SIGNINS.update(
        conn,
        signin_id,
        {"signed_out_at": out_at, "status": "signed_out"},
        actor,
        now,
    )


def stage_door_summary(conn: Conn, performance_id: int) -> dict[str, Any]:
    """Signed in, still inside, and earliest arrival."""
    door_rows = query_dicts(
        conn,
        """
        SELECT person_id, signed_in_at, status
        FROM stage_door_signins
        WHERE performance_id = ?
        ORDER BY signed_in_at, id
        """,
        (performance_id,),
    )
    inside = [row for row in door_rows if row["status"] == "in_building"]
    return {
        "performance_id": performance_id,
        "signins": len(door_rows),
        "people": len({int(row["person_id"]) for row in door_rows}),
        "in_building": len(inside),
        "signed_out": count_status(door_rows, "signed_out"),
        "earliest_signin": str(door_rows[0]["signed_in_at"]) if door_rows else "",
        "latest_signin": str(door_rows[-1]["signed_in_at"]) if door_rows else "",
    }
