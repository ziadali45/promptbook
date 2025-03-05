"""Pit musician engagements and calls."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, make_person, make_production, raises_code
from promptbook.analytics_season import musician_exposure_by_production
from promptbook.musicians import (
    MusicianEngagement,
    book_call,
    calls_by_instrument,
    engage_musician,
    engagement_fees,
    get_engagement,
    list_calls,
    list_engagements,
    set_call_status,
    set_engagement_status,
    settle_call,
    update_engagement,
)


def _violinist(conn: sqlite3.Connection) -> MusicianEngagement:
    player = make_person(conn, code="PER-VIOLIN", name="Vera Violin", kind="musician")
    hamlet = make_production(conn)
    return act(
        engage_musician,
        conn,
        code="ENG-VIOLIN-1",
        person_id=player.id,
        production_id=hamlet.id,
        instrument="violin",
        chair_number=1,
        fee_cents=240000,
        starts_on="2027-03-01",
        ends_on="2027-03-20",
    )


def test_engagement_confirmation(db: sqlite3.Connection) -> None:
    violin_chair = _violinist(db)
    assert violin_chair.status == "offered"
    assert violin_chair.outstanding_cents == 240000
    confirmed = act(set_engagement_status, db, violin_chair.id, status="confirmed")
    assert confirmed.status == "confirmed"
    assert get_engagement(db, violin_chair.id).instrument == "violin"
    assert list_engagements(db, status="confirmed").total == 1
    renamed = act(update_engagement, db, violin_chair.id, instrument="violin")
    assert renamed.chair_number == 1


def test_call_settlement_moves_paid_total(db: sqlite3.Connection) -> None:
    violin_chair = _violinist(db)
    act(set_engagement_status, db, violin_chair.id, status="confirmed")
    opening_call = act(
        book_call,
        db,
        violin_chair.id,
        call_on="2027-03-01",
        fee_cents=30000,
        doubling_instrument="viola",
    )
    with raises_code("call_not_played"):
        act(settle_call, db, opening_call.id)
    act(set_call_status, db, opening_call.id, status="played")
    with raises_code("call_settle_via_settle"):
        act(set_call_status, db, opening_call.id, status="paid")
    settled = act(settle_call, db, opening_call.id)
    assert settled.settled
    assert get_engagement(db, violin_chair.id).paid_cents == 30000
    assert list_calls(db, violin_chair.id, status="paid").total == 1
    with raises_code("engagement_has_payments"):
        act(set_engagement_status, db, violin_chair.id, status="cancelled")


def test_musician_reports_and_exposure(db: sqlite3.Connection) -> None:
    violin_chair = _violinist(db)
    act(set_engagement_status, db, violin_chair.id, status="confirmed")
    opening_call = act(book_call, db, violin_chair.id, call_on="2027-03-01", fee_cents=30000)
    act(set_call_status, db, opening_call.id, status="played")
    act(settle_call, db, opening_call.id)
    fee_rows = engagement_fees(db)
    assert fee_rows[0]["instrument"] == "violin"
    assert fee_rows[0]["outstanding_cents"] == 210000
    call_rows = calls_by_instrument(db)
    assert call_rows[0]["paid_calls"] == 1
    assert call_rows[0]["paid_cents"] == 30000
    exposure = musician_exposure_by_production(db)
    assert exposure[0]["production_code"] == "PROD-HAMLET"
    assert exposure[0]["players"] == 1
    assert exposure[0]["paid_bp"] == 1250


def test_musician_cli_round_trip(cli: CliRunner) -> None:
    person = cli.ok(
        "people", "add", "--code", "PER-CELLO", "--name", "Celia Cello", "--kind", "musician"
    )
    production = cli.ok(
        "productions",
        "add",
        "--code",
        "PROD-CLI",
        "--title",
        "Cli Production",
        "--playwright",
        "Cli Writer",
        "--opens-on",
        "2027-03-01",
        "--closes-on",
        "2027-03-20",
    )
    engagement = cli.ok(
        "musician-engagements",
        "add",
        "--code",
        "ENG-CELLO",
        "--instrument",
        "cello",
        "--person-id",
        str(person["id"]),
        "--production-id",
        str(production["id"]),
        "--starts-on",
        "2027-03-01",
        "--ends-on",
        "2027-03-20",
        "--fee-cents",
        "900.00",
    )
    assert engagement["fee_cents"] == 90000
    cli.ok(
        "musician-engagements",
        "status",
        "--id",
        str(engagement["id"]),
        "--status",
        "confirmed",
    )


def test_musician_call_cli_settlement(cli: CliRunner) -> None:
    person = cli.ok(
        "people", "add", "--code", "PER-OBOE", "--name", "Olive Oboe", "--kind", "musician"
    )
    production = cli.ok(
        "productions",
        "add",
        "--code",
        "PROD-OBOE",
        "--title",
        "Oboe Production",
        "--playwright",
        "Cli Writer",
        "--opens-on",
        "2027-03-01",
        "--closes-on",
        "2027-03-20",
    )
    engagement = cli.ok(
        "musician-engagements",
        "add",
        "--code",
        "ENG-OBOE",
        "--instrument",
        "oboe",
        "--person-id",
        str(person["id"]),
        "--production-id",
        str(production["id"]),
        "--starts-on",
        "2027-03-01",
        "--ends-on",
        "2027-03-20",
        "--fee-cents",
        "900.00",
    )
    call = cli.ok(
        "musician-calls",
        "add",
        "--id",
        str(engagement["id"]),
        "--call-on",
        "2027-03-01",
        "--fee-cents",
        "150.00",
    )
    cli.ok("musician-calls", "status", "--id", str(call["id"]), "--status", "played")
    settled = cli.ok("musician-calls", "settle", "--id", str(call["id"]))
    assert settled["status"] == "paid"
    fees = cli.ok("musician-engagements", "fees")
    assert fees["items"][0]["paid_cents"] == 15000
    exposure = cli.ok("analytics", "musician-exposure")
    assert exposure["items"] == []
