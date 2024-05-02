"""Front of house: ushers, incidents, lost property, merchandise."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, make_performance, make_person, raises_code
from promptbook.front_house import (
    create_incident,
    create_lost_property,
    create_shift,
    open_incidents,
    set_lost_property_status,
    stale_lost_property,
)
from promptbook.merchandise import (
    create_merchandise,
    get_merchandise,
    merch_summary,
    sell_merchandise,
    set_merchandise_active,
)
from promptbook.people import set_person_active


def test_usher_shift_overlap(db: sqlite3.Connection) -> None:
    _production_id, performance_id = make_performance(db)
    person = make_person(db)
    act(
        create_shift,
        db,
        performance_id,
        person_id=person.id,
        starts_at="18:30",
        ends_at="22:30",
        role="lead",
    )
    with raises_code("shift_overlap"):
        act(
            create_shift,
            db,
            performance_id,
            person_id=person.id,
            starts_at="19:00",
            ends_at="20:00",
        )
    with raises_code("shift_times_inverted"):
        act(
            create_shift,
            db,
            performance_id,
            person_id=person.id,
            starts_at="23:00",
            ends_at="22:00",
        )


def test_incidents_and_lost_property(db: sqlite3.Connection) -> None:
    act(
        create_incident,
        db,
        reported_on="2027-03-01",
        kind="medical",
        severity="serious",
        description="Patron fainted in the foyer",
    )
    act(
        create_incident,
        db,
        reported_on="2027-03-02",
        kind="disruption",
        description="Latecomer argument",
    )
    open_rows = open_incidents(db, as_of="2027-03-11")
    assert open_rows[0]["severity"] == "serious"
    assert open_rows[0]["days_open"] == 10
    item = act(
        create_lost_property,
        db,
        found_on="2027-01-01",
        description="Blue umbrella",
        location="cloakroom",
    )
    assert stale_lost_property(db, as_of="2027-04-01")[0]["days_held"] == 90
    with raises_code("lost_claimant_required"):
        act(set_lost_property_status, db, item.id, status="claimed")
    claimed = act(
        set_lost_property_status,
        db,
        item.id,
        status="claimed",
        claimed_by="Ada",
    )
    assert claimed.claimed_by == "Ada"


def test_merchandise_stock_and_cli(db: sqlite3.Connection, cli: CliRunner) -> None:
    item = act(
        create_merchandise,
        db,
        code="MERCH-PROG",
        name="Programme",
        price_cents="5.00",
        stock=10,
    )
    sale = act(sell_merchandise, db, item.id, sold_on="2027-03-01", quantity=3)
    assert sale.total_cents == 1500
    assert get_merchandise(db, item.id).stock == 7
    with raises_code("merchandise_out_of_stock"):
        act(sell_merchandise, db, item.id, sold_on="2027-03-01", quantity=8)
    assert merch_summary(db)[0]["revenue_cents"] == 1500
    created = cli.ok(
        "merchandise",
        "add",
        "--code",
        "MERCH-MUG",
        "--name",
        "Mug",
        "--price-cents",
        "12.00",
        "--stock",
        "4",
    )
    sold = cli.ok(
        "merch-sales",
        "sell",
        "--id",
        str(created["id"]),
        "--sold-on",
        "2027-03-01",
        "--quantity",
        "2",
    )
    assert sold["total_cents"] == 2400
    assert cli.ok("merchandise", "summary")["items"][0]["units_sold"] == 2


def test_front_house_guards(db: sqlite3.Connection) -> None:
    _production_id, performance_id = make_performance(db)
    person = make_person(db)
    act(set_person_active, db, person.id, active=False)
    with raises_code("person_inactive"):
        act(
            create_shift,
            db,
            performance_id,
            person_id=person.id,
            starts_at="18:30",
            ends_at="22:30",
        )
    with raises_code("stale_window_invalid"):
        stale_lost_property(db, as_of="2027-01-01", days=9999)
    item = act(
        create_merchandise,
        db,
        code="MERCH-CAP",
        name="Cap",
        price_cents="10.00",
        stock=2,
    )
    act(set_merchandise_active, db, item.id, active=False)
    with raises_code("merchandise_inactive"):
        act(sell_merchandise, db, item.id, sold_on="2027-03-01", quantity=1)
