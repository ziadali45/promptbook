"""Production load-ins: getting the show into the building.

Crew and truck counts are planned per venue date; a
load-in cannot complete before it has arrived, and the
summary totals the labour a production has committed.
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
from promptbook.venues import get_venue

LOAD_IN_STATUSES = ("planned", "arrived", "complete", "cancelled")


@dataclass(frozen=True)
class LoadIn(TimestampedRecord):
    production_id: int
    venue_id: int
    load_in_on: str
    crew_size: int
    truck_count: int
    status: str
    notes: str


_LOAD_INS = Family("production_load_ins", LoadIn, "load_in")
get_load_in = _LOAD_INS.get
list_load_ins = _LOAD_INS.child_lister(
    get_production, "production_id", "load_in_on", status_choices=LOAD_IN_STATUSES
)


def plan_load_in(
    conn: Conn,
    production_id: int,
    venue_id: int,
    *,
    actor: str,
    load_in_on: str,
    crew_size: int = 0,
    truck_count: int = 0,
    now: Stamp = None,
) -> LoadIn:
    """Plan a load-in day at a venue."""
    production = get_production(conn, production_id)
    venue = get_venue(conn, venue_id)
    if crew_size < 0 or truck_count < 0:
        raise validation("load_in_size", "crew and trucks are counts")
    clash = query_dicts(
        conn,
        "SELECT id FROM production_load_ins WHERE production_id = ?"
        " AND venue_id = ? AND load_in_on = ? AND status != 'cancelled'",
        (
            production.id,
            venue.id,
            parse_date("load_in_on", load_in_on).isoformat(),
        ),
    )
    if clash:
        raise conflict("load_in_clash", "load-in already planned that day")
    return _LOAD_INS.create(
        conn,
        {
            "production_id": production.id,
            "venue_id": venue.id,
            "load_in_on": parse_date("load_in_on", load_in_on).isoformat(),
            "crew_size": crew_size,
            "truck_count": truck_count,
            "status": "planned",
        },
        actor,
        now,
    )


def advance_load_in(
    conn: Conn,
    load_in_id: int,
    *,
    actor: str,
    complete: bool = False,
    now: Stamp = None,
) -> LoadIn:
    """Mark a load-in arrived, then complete."""
    load_in = get_load_in(conn, load_in_id)
    if complete and load_in.status != "arrived":
        raise conflict("load_in_not_arrived", "load-in has not arrived yet")
    if not complete and load_in.status != "planned":
        raise conflict("load_in_not_planned", "load-in is not planned")
    return _LOAD_INS.update(
        conn,
        load_in_id,
        {"status": "complete" if complete else "arrived"},
        actor,
        now,
    )


def load_in_summary(conn: Conn, production_id: int) -> dict[str, Any]:
    """Crew and truck commitment across a production's load-ins."""
    load_rows = query_dicts(
        conn,
        "SELECT status, crew_size, truck_count FROM production_load_ins"
        " WHERE production_id = ?",
        (production_id,),
    )
    live = [row for row in load_rows if row["status"] != "cancelled"]
    complete = sum(1 for row in live if row["status"] == "complete")
    return {
        "production_id": production_id,
        "load_ins": len(live),
        "complete": complete,
        "crew_total": sum(int(row["crew_size"]) for row in live),
        "trucks_total": sum(int(row["truck_count"]) for row in live),
        "complete_bp": share_bp(complete, len(live)),
    }
