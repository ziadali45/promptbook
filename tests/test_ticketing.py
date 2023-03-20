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
        db, actor=ACTOR, now=NOW, code="VEN-GRAND", name="Grand",
        capacity=10,
    )
    performance = act(
        schedule_performance, db, production.id, venue.id,
        performance_on="2027-03-01", starts_at="19:30",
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
