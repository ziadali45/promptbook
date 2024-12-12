"""Gala events and auction lots."""

from __future__ import annotations

import sqlite3
from typing import Any

from conftest import CliRunner, act, raises_code
from promptbook.gala import (
    GalaEvent,
    event_progress,
    get_event,
    lots_by_donor,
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


def test_sale_moves_event_total(db: sqlite3.Connection) -> None:
    spring_gala = _gala(db)
    act(set_event_status, db, spring_gala.id, status="open")
    signed_poster = act(
        pledge_lot,
        db,
        spring_gala.id,
        donor="Poster Donor",
        title="Signed poster",
        reserve_cents=50000,
    )
    act(set_lot_status, db, signed_poster.id, status="offered")
    with raises_code("auction_bid_below_reserve"):
        act(sell_lot, db, signed_poster.id, winner="Bidder One", winning_bid_cents=40000)
    with raises_code("auction_winner_required"):
        act(sell_lot, db, signed_poster.id, winner="  ", winning_bid_cents=75000)
    with raises_code("auction_sell_via_sell"):
        act(set_lot_status, db, signed_poster.id, status="sold")
    sold_poster = act(
        sell_lot,
        db,
        signed_poster.id,
        winner="Bidder One",
        winning_bid_cents=75000,
    )
    assert sold_poster.over_reserve_cents == 25000
    updated_gala = get_event(db, spring_gala.id)
    assert updated_gala.raised_cents == 75000
    assert updated_gala.remaining_cents == 25000
    with raises_code("gala_has_sales"):
        act(set_event_status, db, spring_gala.id, status="cancelled")


def test_gala_reports_and_closing(db: sqlite3.Connection) -> None:
    spring_gala = _gala(db)
    act(set_event_status, db, spring_gala.id, status="open")
    signed_poster = act(
        pledge_lot,
        db,
        spring_gala.id,
        donor="Poster Donor",
        title="Signed poster",
        reserve_cents=50000,
    )
    act(set_lot_status, db, signed_poster.id, status="offered")
    act(sell_lot, db, signed_poster.id, winner="Bidder One", winning_bid_cents=75000)
    dinner_lot = act(
        pledge_lot,
        db,
        spring_gala.id,
        donor="Dinner Donor",
        title="Dinner for two",
        reserve_cents=20000,
    )
    act(set_lot_status, db, dinner_lot.id, status="offered")
    with raises_code("gala_lots_offered"):
        act(set_event_status, db, spring_gala.id, status="closed")
    progress = event_progress(db)
    assert progress[0]["raised_cents"] == 75000
    assert progress[0]["remaining_cents"] == 25000
    assert progress[0]["sold_lots"] == 1
    assert progress[0]["offered_lots"] == 1
    donors = lots_by_donor(db)
    assert donors[0]["donor"] == "Poster Donor"
    assert donors[0]["over_reserve_cents"] == 25000
    act(set_lot_status, db, dinner_lot.id, status="unsold")
    closed = act(set_event_status, db, spring_gala.id, status="closed")
    assert closed.status == "closed"


def _cli_gala(cli: CliRunner) -> dict[str, Any]:
    return cli.ok(
        "gala-events",
        "add",
        "--code",
        "GALA-CLI",
        "--title",
        "Cli Gala",
        "--event-on",
        "2027-04-15",
        "--target-cents",
        "1000.00",
    )


def test_gala_cli_lot_offer(cli: CliRunner) -> None:
    cli_gala = _cli_gala(cli)
    lot = cli.ok(
        "auction-lots",
        "add",
        "--id",
        str(cli_gala["id"]),
        "--donor",
        "Cli Donor",
        "--title",
        "Signed poster",
        "--reserve-cents",
        "500.00",
    )
    assert lot["reserve_cents"] == 50000
    cli.ok("gala-events", "status", "--id", str(cli_gala["id"]), "--status", "open")
    offered = cli.ok(
        "auction-lots",
        "status",
        "--id",
        str(lot["id"]),
        "--status",
        "offered",
    )
    assert offered["status"] == "offered"


def test_gala_cli_sale_and_reports(cli: CliRunner) -> None:
    cli_gala = _cli_gala(cli)
    gala_id = str(cli_gala["id"])
    lot = cli.ok(
        "auction-lots",
        "add",
        "--id",
        gala_id,
        "--donor",
        "Cli Donor",
        "--title",
        "Signed poster",
        "--reserve-cents",
        "500.00",
    )
    cli.ok("gala-events", "status", "--id", gala_id, "--status", "open")
    cli.ok("auction-lots", "status", "--id", str(lot["id"]), "--status", "offered")
    sold = cli.ok(
        "auction-lots",
        "sell",
        "--id",
        str(lot["id"]),
        "--winner",
        "Bidder One",
        "--winning-bid-cents",
        "75000",
    )
    assert sold["status"] == "sold"
    progress = cli.ok("gala-events", "progress")
    assert progress["items"][0]["raised_cents"] == 75000
    assert progress["items"][0]["sold_lots"] == 1
    donors = cli.ok("auction-lots", "donors")
    assert donors["items"][0]["donor"] == "Cli Donor"
    assert donors["items"][0]["winning_bid_cents"] == 75000
