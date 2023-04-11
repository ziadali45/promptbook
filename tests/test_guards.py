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
    venue = create_venue(
        db, actor=ACTOR, now=NOW, code="VEN-A", name="A", capacity=5
    )
    act(set_venue_active, db, venue.id, active=False)
    with raises_code("venue_inactive"):
        act(
            book_venue, db, venue.id, booking_on="2027-03-01",
            starts_at="18:00", ends_at="20:00",
        )
    with raises_code("venue_inactive"):
        act(
            schedule_performance, db, production.id, venue.id,
            performance_on="2027-03-01", starts_at="19:30",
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
