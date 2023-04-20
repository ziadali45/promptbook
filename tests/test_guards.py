"""Guard branches: inactive, closed, mismatched records."""

from __future__ import annotations

import sqlite3

from conftest import (
    ACTOR,
    NOW,
    act,
    make_person,
    make_production,
    make_role,
    raises_code,
)
from promptbook.castings import create_casting
from promptbook.costumes import create_costume, schedule_fitting
from promptbook.performances import schedule_performance
from promptbook.props import assign_prop, create_prop
from promptbook.roles import create_role
from promptbook.store import insert_row, update_row
from promptbook.ticketing import create_ticket_type, sell_tickets
from promptbook.venue_bookings import book_venue
from promptbook.venues import create_venue, set_venue_active


def test_inactive_and_closed_guards(db: sqlite3.Connection) -> None:
    production = make_production(db)
    person = make_person(db)
    role = make_role(db, production.id)
    venue = create_venue(db, actor=ACTOR, now=NOW, code="VEN-A", name="A", capacity=5)
    act(set_venue_active, db, venue.id, active=False)
    with raises_code("venue_inactive"):
        act(
            book_venue,
            db,
            venue.id,
            booking_on="2027-03-01",
            starts_at="18:00",
            ends_at="20:00",
        )
    with raises_code("venue_inactive"):
        act(
            schedule_performance,
            db,
            production.id,
            venue.id,
            performance_on="2027-03-01",
            starts_at="19:30",
        )
    from promptbook.people import set_person_active
    from promptbook.roles import set_role_active

    act(set_role_active, db, role.id, active=False)
    with raises_code("role_inactive"):
        act(create_casting, db, role.id, person.id)
    act(set_role_active, db, role.id, active=True)
    act(set_person_active, db, person.id, active=False)
    with raises_code("person_inactive"):
        act(create_casting, db, role.id, person.id)


def test_closed_production_guards(db: sqlite3.Connection) -> None:
    from promptbook.productions import set_production_status

    production = make_production(db)
    venue = create_venue(db, actor=ACTOR, now=NOW, code="VEN-B", name="B", capacity=5)
    for status in ("casting", "rehearsing", "tech", "running", "closed"):
        act(set_production_status, db, production.id, status=status)
    with raises_code("production_closed"):
        act(create_role, db, production.id, code="ROLE-X", name="X")
    with raises_code("production_closed"):
        act(
            schedule_performance,
            db,
            production.id,
            venue.id,
            performance_on="2027-03-01",
            starts_at="19:30",
        )


def test_performance_clash_and_doors(db: sqlite3.Connection) -> None:
    production = make_production(db)
    venue = create_venue(db, actor=ACTOR, now=NOW, code="VEN-C", name="C", capacity=5)
    act(
        schedule_performance,
        db,
        production.id,
        venue.id,
        performance_on="2027-03-01",
        starts_at="19:30",
    )
    with raises_code("performance_clash"):
        act(
            schedule_performance,
            db,
            production.id,
            venue.id,
            performance_on="2027-03-01",
            starts_at="19:30",
        )
    with raises_code("doors_after_curtain"):
        act(
            schedule_performance,
            db,
            production.id,
            venue.id,
            performance_on="2027-03-02",
            starts_at="19:30",
            doors_at="20:00",
        )


def test_inventory_unavailable_guards(db: sqlite3.Connection) -> None:
    production = make_production(db)
    person = make_person(db)
    prop = create_prop(
        db,
        actor=ACTOR,
        now=NOW,
        code="PROP-LOST",
        name="Lost",
        condition="lost",
    )
    with raises_code("prop_unavailable"):
        act(assign_prop, db, prop.id, production.id)
    costume = create_costume(
        db,
        actor=ACTOR,
        now=NOW,
        code="COS-OLD",
        name="Old",
        condition="retired",
    )
    with raises_code("costume_unavailable"):
        act(
            schedule_fitting,
            db,
            costume.id,
            person.id,
            production.id,
            fitting_on="2027-02-10",
        )


def test_store_row_guards(db: sqlite3.Connection) -> None:
    with raises_code("unknown_table"):
        insert_row(db, "secrets", {"id": 1})
    with raises_code("unknown_column"):
        insert_row(db, "people", {"secret": 1})
    with raises_code("insert_empty"):
        insert_row(db, "people", {})
    with raises_code("update_invalid"):
        update_row(db, "people", 1, {})
    with raises_code("update_invalid"):
        update_row(db, "people", 1, {"id": 2})


def test_ticket_type_guards(db: sqlite3.Connection) -> None:
    from promptbook.performances import set_performance_status
    from promptbook.ticketing import set_ticket_type_active

    production = make_production(db)
    venue = create_venue(db, actor=ACTOR, now=NOW, code="VEN-D", name="D", capacity=5)
    first = act(
        schedule_performance,
        db,
        production.id,
        venue.id,
        performance_on="2027-03-01",
        starts_at="19:30",
    )
    second = act(
        schedule_performance,
        db,
        production.id,
        venue.id,
        performance_on="2027-03-02",
        starts_at="19:30",
    )
    ticket_type = act(
        create_ticket_type,
        db,
        first.id,
        code="STD",
        name="Standard",
        price_cents="10.00",
    )
    act(set_performance_status, db, second.id, status="on_sale")
    with raises_code("ticket_type_mismatch"):
        act(
            sell_tickets,
            db,
            second.id,
            ticket_type.id,
            sold_on="2027-02-01",
        )
    act(set_performance_status, db, first.id, status="on_sale")
    act(set_ticket_type_active, db, ticket_type.id, active=False)
    with raises_code("ticket_type_inactive"):
        act(
            sell_tickets,
            db,
            first.id,
            ticket_type.id,
            sold_on="2027-02-01",
        )
