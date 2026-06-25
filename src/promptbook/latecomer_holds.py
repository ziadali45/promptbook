"""Performance latecomer holds: seats kept past curtain.

Front of house holds a party's seats until a stated time;
seating or releasing the hold is recorded so the house
report can explain empty seats in a sold-out house.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_time

HOLD_STATUSES = ("held", "seated", "released", "no_show")


@dataclass(frozen=True)
class LatecomerHold(TimestampedRecord):
    performance_id: int
    party_name: str
    seats: int
    held_until: str
    status: str
    notes: str


_HOLDS = Family("performance_latecomer_holds", LatecomerHold, "latecomer_hold")
get_latecomer_hold = _HOLDS.get
list_latecomer_holds = _HOLDS.child_lister(
    get_performance, "performance_id", "held_until", status_choices=HOLD_STATUSES
)


def hold_latecomer_seats(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    party_name: str,
    held_until: str,
    seats: int = 1,
    now: Stamp = None,
) -> LatecomerHold:
    """Hold seats for a late party until a stated time."""
    performance = get_performance(conn, performance_id)
    if not party_name.strip():
        raise validation("hold_party", "party name is required")
    if seats < 1 or seats > performance.capacity:
        raise conflict("hold_seats", "held seats exceed capacity")
    return _HOLDS.create(
        conn,
        {
            "performance_id": performance.id,
            "party_name": party_name.strip(),
            "seats": seats,
            "held_until": parse_time("held_until", held_until),
            "status": "held",
        },
        actor,
        now,
    )


def settle_latecomer_hold(
    conn: Conn,
    hold_id: int,
