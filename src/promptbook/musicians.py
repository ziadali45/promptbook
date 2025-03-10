"""Pit musician engagements and per-performance calls.

An engagement binds a player to a production chair for a
run; each call is one played service. Settling a played
call moves its fee into the engagement paid total in the
same transaction, so the two never drift apart.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.performances import get_performance
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, audit_event, mutation, query_dicts, update_row
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec

ENGAGEMENT_STATUSES = ("offered", "confirmed", "declined", "completed", "cancelled")
ENGAGEMENT_TRANSITIONS = {
    "offered": ("confirmed", "declined", "cancelled"),
    "confirmed": ("completed", "cancelled"),
    "declined": ("offered",),
    "completed": (),
    "cancelled": ("offered",),
}


@dataclass(frozen=True)
class MusicianEngagement(TimestampedRecord):
    code: str
    person_id: int
    production_id: int
    instrument: str
    chair_number: int
    fee_cents: int
    paid_cents: int
    starts_on: str
    ends_on: str
    status: str
    notes: str

    @property
    def outstanding_cents(self) -> int:
        return max(self.fee_cents - self.paid_cents, 0)


_ENGAGEMENTS = Family("musician_engagements", MusicianEngagement, "musician_engagement")
_ENGAGEMENT_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "instrument": ("text", 120),
    "chair_number": ("int", (1, 64, False)),
    "fee_cents": ("money_cents", (0, 10_000_000_000, False)),
    "notes": ("optional_text", 500),
}
get_engagement = _ENGAGEMENTS.get
update_engagement = _ENGAGEMENTS.updater(_ENGAGEMENT_SPECS, unique_field="code")
list_engagements = _ENGAGEMENTS.lister("starts_on", {"status": ENGAGEMENT_STATUSES}, active=False)

engage_musician = _ENGAGEMENTS.creator(
    _ENGAGEMENT_SPECS,
    "code",
    "instrument",
    defaults={"chair_number": 1, "fee_cents": 0, "paid_cents": 0, "status": "offered"},
    active=False,
    dates=("starts_on", "ends_on"),
    required_dates=("starts_on", "ends_on"),
    refs=(("person_id", get_person), ("production_id", get_production)),
    required_refs=("person_id", "production_id"),
    window=("starts_on", "ends_on", "engagement_window_invalid", "ends before it starts"),
    unique_field="code",
)


def _engagement_guard(
    conn: Conn, engagement: MusicianEngagement, target: str, extra: dict[str, Any]
) -> None:
    if target == "confirmed":
        clashes = query_dicts(
            conn,
            """
            SELECT COUNT(*) AS clashes FROM musician_engagements
            WHERE person_id = ? AND id != ? AND status = 'confirmed'
              AND starts_on <= ? AND ends_on >= ?
            """,
            (engagement.person_id, engagement.id, engagement.ends_on, engagement.starts_on),
        )
        if int(clashes[0]["clashes"]):
            raise conflict("musician_double_booked", "player already confirmed then")
    if target == "cancelled" and engagement.paid_cents:
        raise conflict("engagement_has_payments", "paid engagement cannot cancel")


set_engagement_status = status_setter(
    "musician_engagements",
    "musician_engagement",
    get_engagement,
    ENGAGEMENT_STATUSES,
    ENGAGEMENT_TRANSITIONS,
    guard=_engagement_guard,
)


CALL_STATUSES = ("scheduled", "played", "paid", "absent", "cancelled")
CALL_TRANSITIONS = {
    "scheduled": ("played", "absent", "cancelled"),
    "played": ("paid", "scheduled"),
    "paid": (),
    "absent": ("scheduled",),
    "cancelled": ("scheduled",),
}


@dataclass(frozen=True)
class MusicianCall(TimestampedRecord):
    engagement_id: int
    performance_id: int | None
    call_on: str
    fee_cents: int
    doubling_instrument: str
    status: str
    notes: str

    @property
    def settled(self) -> bool:
        return self.status == "paid"


_CALLS = Family("musician_calls", MusicianCall, "musician_call")
_CALL_SPECS: dict[str, FieldSpec] = {
    "fee_cents": ("money_cents", (0, 10_000_000_000, False)),
    "doubling_instrument": ("optional_text", 120),
    "notes": ("optional_text", 500),
}
get_call = _CALLS.get
update_call = _CALLS.updater(_CALL_SPECS)
list_calls = _CALLS.child_lister(get_engagement, "engagement_id", "call_on", CALL_STATUSES)


def _call_parent_guard(engagement: MusicianEngagement) -> None:
    if engagement.status not in ("offered", "confirmed"):
        raise conflict("engagement_not_open", "calls need an open engagement")


book_call = _CALLS.child_creator(
    get_engagement,
    "engagement_id",
    _CALL_SPECS,
    defaults={"fee_cents": 0, "status": "scheduled"},
    dates=("call_on",),
    required_dates=("call_on",),
    refs=(("performance_id", get_performance),),
    parent_guard=_call_parent_guard,
)


def _call_guard(conn: Conn, call: MusicianCall, target: str, extra: dict[str, Any]) -> None:
    if target == "paid":
        raise conflict("call_settle_via_settle", "settle through settle so totals move")


set_call_status = status_setter(
    "musician_calls",
    "musician_call",
    get_call,
    CALL_STATUSES,
    CALL_TRANSITIONS,
    guard=_call_guard,
)


def settle_call(conn: Conn, call_id: int, *, actor: str, now: Stamp = None) -> MusicianCall:
    """Settle a played call into the engagement paid total."""
    with mutation(conn, actor, now) as (_actor, stamp):
        played_call = get_call(conn, call_id)
        if played_call.status != "played":
            raise conflict("call_not_played", "only a played call can settle")
        engagement = get_engagement(conn, played_call.engagement_id)
        update_row(
            conn,
            "musician_calls",
            call_id,
            {"status": "paid", "updated_at": stamp},
        )
        update_row(
            conn,
            "musician_engagements",
            engagement.id,
            {
                "paid_cents": engagement.paid_cents + played_call.fee_cents,
                "updated_at": stamp,
            },
        )
        audit_event(conn, _actor, stamp, "musician_call.settled", "musician_call", call_id, "")
    return get_call(conn, call_id)


def engagement_fees(conn: Conn) -> list[dict[str, Any]]:
    """Engagement fee and paid totals grouped by instrument."""
    return query_dicts(
        conn,
        """
        SELECT instrument, COUNT(*) AS engagements,
               SUM(status = 'confirmed') AS confirmed,
               SUM(fee_cents) AS fee_cents,
               SUM(paid_cents) AS paid_cents,
               SUM(fee_cents - paid_cents) AS outstanding_cents
        FROM musician_engagements
        WHERE status IN ('offered', 'confirmed', 'completed')
        GROUP BY instrument
        ORDER BY outstanding_cents DESC, instrument
        """,
    )


def calls_by_instrument(conn: Conn) -> list[dict[str, Any]]:
    """Played, paid, and absent calls grouped by instrument."""
    return query_dicts(
        conn,
        """
        SELECT e.instrument, COUNT(c.id) AS calls,
               SUM(c.status = 'played') AS played_unpaid,
               SUM(c.status = 'paid') AS paid_calls,
               SUM(c.status = 'absent') AS absent_calls,
               SUM(CASE WHEN c.status = 'paid'
                        THEN c.fee_cents ELSE 0 END) AS paid_cents
        FROM musician_calls c
        JOIN musician_engagements e ON e.id = c.engagement_id
        WHERE c.status != 'cancelled'
        GROUP BY e.instrument
        ORDER BY calls DESC, e.instrument
        """,
    )
