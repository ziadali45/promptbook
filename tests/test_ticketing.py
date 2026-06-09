"""Performances and ticketing: capacity and money guards."""

from __future__ import annotations

import sqlite3

from conftest import act, make_performance, raises_code
from promptbook.performances import (
    get_performance,
    list_performances,
    performances_between,
    set_performance_status,
    venue_load_by_month,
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


def test_performance_schedule(db: sqlite3.Connection) -> None:
    ticketing_production, ticketing_performance = make_performance(db)
    performance = get_performance(db, ticketing_performance)
    assert performance.capacity == 10
    assert performance.status == "scheduled"
    assert list_performances(db, ticketing_production).total == 1
    between = performances_between(db, since="2027-03-01", until="2027-03-31")
    assert between[0]["venue_code"] == "VEN-GRAND"
    with raises_code("performance_transition_invalid"):
        act(set_performance_status, db, ticketing_performance, status="completed")
    act(set_performance_status, db, ticketing_performance, status="on_sale")
    assert get_performance(db, ticketing_performance).status == "on_sale"


def test_ticket_sales_guards(db: sqlite3.Connection) -> None:
    _ticketing_production, ticketing_performance = make_performance(db)
    standard = act(
        create_ticket_type,
        db,
        ticketing_performance,
        code="STD",
        name="Standard",
        price_cents="25.00",
        allocation=6,
    )
    concession = act(
        create_ticket_type,
        db,
        ticketing_performance,
        code="CONC",
        name="Concession",
        price_cents="15.00",
    )
    assert list_ticket_types(db, ticketing_performance).total == 2
    with raises_code("performance_not_on_sale"):
        act(
            sell_tickets,
            db,
            ticketing_performance,
            standard.id,
            sold_on="2027-02-01",
            quantity=2,
        )
    act(set_performance_status, db, ticketing_performance, status="on_sale")
    sale = act(
        sell_tickets,
        db,
        ticketing_performance,
        standard.id,
        sold_on="2027-02-01",
        quantity=4,
        buyer_name="Ada",
    )
    assert sale.total_cents == 10000
    assert sold_quantity(db, ticketing_performance) == 4
    with raises_code("ticket_allocation_exceeded"):
        act(
            sell_tickets,
            db,
            ticketing_performance,
            standard.id,
            sold_on="2027-02-02",
            quantity=3,
        )
    with raises_code("performance_sold_out"):
        act(
            sell_tickets,
            db,
            ticketing_performance,
            concession.id,
            sold_on="2027-02-02",
            quantity=7,
        )
    comp = act(
        sell_tickets,
        db,
        ticketing_performance,
        concession.id,
        sold_on="2027-02-03",
        quantity=2,
        channel="comp",
    )
    assert comp.total_cents == 0
    act(set_sale_status, db, sale.id, status="refunded")
    assert get_sale(db, sale.id).status == "refunded"
    assert sold_quantity(db, ticketing_performance) == 2
    assert list_sales(db, ticketing_performance, status="confirmed").total == 1
    summary = box_office_summary(db, ticketing_performance)
    assert {row["status"] for row in summary} == {"confirmed", "refunded"}
    by_type = sales_by_type(db, ticketing_performance)
    assert by_type[0]["remaining"] == 8


def test_venue_load_by_month(db: sqlite3.Connection) -> None:
    _ticketing_production, ticketing_performance = make_performance(db)
    load = venue_load_by_month(db)
    assert load[0]["venue_code"] == "VEN-GRAND"
    assert load[0]["performances"] == 1
    assert load[0]["seats_offered"] == 10
    act(set_performance_status, db, ticketing_performance, status="cancelled")
    cancelled_load = venue_load_by_month(db)
    assert cancelled_load[0]["cancelled"] == 1
    assert cancelled_load[0]["seats_offered"] == 0


def test_performance_timing(db: sqlite3.Connection) -> None:
    from promptbook.performances import performance_timing

    _ticketing_production, ticketing_performance = make_performance(db)
    timing = performance_timing(db, ticketing_performance)
    assert timing["doors_lead_minutes"] == 30
    assert timing["total_minutes"] == 140
    assert timing["finishes_at"] == "21:50"
    assert timing["finishes_next_day"] is False
    assert timing["is_matinee"] is False
