"""Performances and ticketing: capacity and money guards."""

from __future__ import annotations

import sqlite3

from conftest import ACTOR, NOW, act, make_production, raises_code
from promptbook.performances import (
    get_performance,
    list_performances,
    performances_between,
    schedule_performance,
    set_performance_status,
)
from promptbook.ticketing import (
    box_office_summary,
    create_ticket_type,
    get_sale,
    list_sales,
    list_ticket_types,
    sales_by_type,
    sell_tickets,
    set_sale_status,
    sold_quantity,
)
from promptbook.venues import create_venue


def make_performance(db: sqlite3.Connection) -> tuple[int, int]:
    production = make_production(db)
    venue = create_venue(
        db,
        actor=ACTOR,
        now=NOW,
        code="VEN-GRAND",
        name="Grand",
        capacity=10,
    )
    performance = act(
        schedule_performance,
        db,
        production.id,
        venue.id,
        performance_on="2027-03-01",
        starts_at="19:30",
        doors_at="19:00",
    )
    return production.id, performance.id


def test_performance_schedule(db: sqlite3.Connection) -> None:
    production_id, performance_id = make_performance(db)
    performance = get_performance(db, performance_id)
    assert performance.capacity == 10
    assert performance.status == "scheduled"
    assert list_performances(db, production_id).total == 1
    between = performances_between(db, since="2027-03-01", until="2027-03-31")
    assert between[0]["venue_code"] == "VEN-GRAND"
    with raises_code("performance_transition_invalid"):
        act(set_performance_status, db, performance_id, status="completed")
    act(set_performance_status, db, performance_id, status="on_sale")
    assert get_performance(db, performance_id).status == "on_sale"


def test_ticket_sales_guards(db: sqlite3.Connection) -> None:
    _production_id, performance_id = make_performance(db)
    standard = act(
        create_ticket_type,
        db,
        performance_id,
        code="STD",
        name="Standard",
        price_cents="25.00",
        allocation=6,
    )
    concession = act(
        create_ticket_type,
        db,
        performance_id,
        code="CONC",
        name="Concession",
        price_cents="15.00",
    )
    assert list_ticket_types(db, performance_id).total == 2
    with raises_code("performance_not_on_sale"):
        act(
            sell_tickets,
            db,
            performance_id,
            standard.id,
            sold_on="2027-02-01",
            quantity=2,
        )
    act(set_performance_status, db, performance_id, status="on_sale")
    sale = act(
        sell_tickets,
        db,
        performance_id,
        standard.id,
        sold_on="2027-02-01",
        quantity=4,
        buyer_name="Ada",
    )
    assert sale.total_cents == 10000
    assert sold_quantity(db, performance_id) == 4
    with raises_code("ticket_allocation_exceeded"):
        act(
            sell_tickets,
            db,
            performance_id,
            standard.id,
            sold_on="2027-02-02",
            quantity=3,
        )
    with raises_code("performance_sold_out"):
        act(
            sell_tickets,
            db,
            performance_id,
            concession.id,
            sold_on="2027-02-02",
            quantity=7,
        )
    comp = act(
        sell_tickets,
        db,
        performance_id,
        concession.id,
        sold_on="2027-02-03",
        quantity=2,
        channel="comp",
    )
    assert comp.total_cents == 0
    act(set_sale_status, db, sale.id, status="refunded")
    assert get_sale(db, sale.id).status == "refunded"
    assert sold_quantity(db, performance_id) == 2
    assert list_sales(db, performance_id, status="confirmed").total == 1
    summary = box_office_summary(db, performance_id)
    assert {row["status"] for row in summary} == {"confirmed", "refunded"}
    by_type = sales_by_type(db, performance_id)
    assert by_type[0]["remaining"] == 8
