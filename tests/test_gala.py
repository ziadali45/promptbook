"""Gala events and auction lots."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.gala import (
    GalaEvent,
    plan_event,
    pledge_lot,
    sell_lot,
    set_event_status,
    set_lot_status,
)


def _gala(conn: sqlite3.Connection) -> GalaEvent:
    return act(
        plan_event,
        conn,
        code="GALA-2027",
        title="Spring Gala",
        event_on="2027-04-15",
        target_cents=100000,
    )


def test_lots_pledge_and_offer(db: sqlite3.Connection) -> None:
    spring_gala = _gala(db)
    signed_poster = act(
        pledge_lot,
        db,
        spring_gala.id,
        donor="Poster Donor",
        title="Signed poster",
        reserve_cents=50000,
    )
    assert signed_poster.status == "pledged"
    with raises_code("gala_not_open"):
        act(sell_lot, db, signed_poster.id, winner="Bidder One", winning_bid_cents=75000)
    act(set_event_status, db, spring_gala.id, status="open")
    with raises_code("auction_lot_not_offered"):
        act(
            sell_lot,
            db,
            signed_poster.id,
            winner="Bidder One",
            winning_bid_cents=75000,
        )
    offered = act(set_lot_status, db, signed_poster.id, status="offered")
    assert offered.status == "offered"
