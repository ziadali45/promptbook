"""Tours, stops, settlement, and tour costs."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.people import Person
from promptbook.productions import Production
from promptbook.tour_logistics import (
    create_freight,
    create_leg,
    create_lodging,
    create_per_diem,
)
from promptbook.tours import create_stop, create_tour, tour_costs, tour_settlement


def test_tour_settlement_and_costs(db: sqlite3.Connection, production: Production) -> None:
    tour = act(
        create_tour,
        db,
        production.id,
        code="TOUR-SPRING",
        name="Spring tour",
        starts_on="2027-04-01",
    )
    act(
        create_stop,
        db,
        tour.id,
        arrives_on="2027-04-02",
        departs_on="2027-04-04",
        city="Leeds",
        guarantee_cents="2000.00",
        split_bp=7000,
        box_office_cents="4000.00",
    )
    with raises_code("tour_stop_overlap"):
        act(create_stop, db, tour.id, arrives_on="2027-04-04", departs_on="2027-04-06", city="York")
    settlement = tour_settlement(db, tour.id)
    assert settlement[0]["split_cents"] == 280000
    assert settlement[0]["due_cents"] == 280000


def test_tour_costs(db: sqlite3.Connection, production: Production, person: Person) -> None:
    tour = act(create_tour, db, production.id, code="TOUR-SPRING", name="Spring tour")
    stop = act(
        create_stop,
        db,
        tour.id,
        arrives_on="2027-04-02",
        departs_on="2027-04-04",
        guarantee_cents="2000.00",
    )
    act(
        create_leg,
        db,
        tour.id,
        from_place="London",
        to_place="Leeds",
        departs_on="2027-04-02",
        cost_cents="300.00",
    )
    act(
        create_lodging,
        db,
        stop.id,
        property="Hotel",
        checkin_on="2027-04-02",
        checkout_on="2027-04-04",
        rooms=2,
        rate_cents="80.00",
    )
    act(
        create_per_diem,
        db,
        tour.id,
        person_id=person.id,
        starts_on="2027-04-02",
        ends_on="2027-04-04",
        rate_cents="25.00",
    )
    act(create_freight, db, tour.id, description="Set truck", cost_cents="500.00")
    costs = tour_costs(db, tour.id)
    assert costs["lodging_cents"] == 32000
    assert costs["per_diem_cents"] == 7500
    assert costs["total_cents"] == 119500
    assert costs["net_cents"] == 200000 - 119500
