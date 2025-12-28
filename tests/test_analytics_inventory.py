"""Inventory analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import make_person, make_production, seed_row
from promptbook.analytics_inventory import (
    costume_cleaning_pipeline,
    costume_condition_value,
    costume_value_by_period,
    fitting_due_pressure,
    fitting_pipeline,
    prop_condition_value,
    prop_location_value,
    prop_shortage_by_production,
    prop_utilisation,
)
from promptbook.people import Person
from promptbook.productions import Production


def test_prop_utilisation(db: sqlite3.Connection, production: Production) -> None:
    chairs = seed_row(
        db, "props", code="PROP-CHAIR", name="Chair", category="furniture", quantity=10
    )
    seed_row(
        db,
        "prop_assignments",
        prop_id=chairs,
        production_id=production.id,
        quantity=4,
        status="checked_out",
    )
    seed_row(
        db,
        "prop_assignments",
        prop_id=chairs,
        production_id=production.id,
        quantity=9,
        status="returned",
    )
    rows = prop_utilisation(db)
    assert rows[0]["owned"] == 10
    assert rows[0]["committed"] == 4
    assert rows[0]["utilisation_bp"] == 4000
    assert rows[0]["free"] == 6


def test_costume_cleaning_pipeline(db: sqlite3.Connection) -> None:
    for code, state in (("COS-1", "clean"), ("COS-2", "clean"), ("COS-3", "laundry")):
        seed_row(db, "costumes", code=code, name=code, cleaning_state=state, cost_cents=1000)
    rows = costume_cleaning_pipeline(db)
    assert rows[0]["cleaning_state"] == "clean"
    assert rows[0]["costume_share_bp"] == 6666
    assert rows[0]["value_cents"] == 2000


def test_fitting_pipeline(db: sqlite3.Connection, production: Production, person: Person) -> None:
    costume = seed_row(db, "costumes", code="COS-FIT", name="Coat")
    seed_row(
        db,
        "costume_fittings",
        costume_id=costume,
        person_id=person.id,
        production_id=production.id,
        fitting_on="2027-02-20",
        status="alterations",
        due_on="2027-02-25",
    )
    pipeline = fitting_pipeline(db, as_of="2027-03-01")
    assert pipeline[0]["overdue"] == 1
    assert pipeline[0]["ready_bp"] == 0


def test_costume_value_by_period(db: sqlite3.Connection) -> None:
    seed_row(
        db,
        "costumes",
        code="COS-V1",
        name="Gown",
        period="victorian",
        cost_cents=9000,
        condition="good",
    )
    seed_row(
        db,
        "costumes",
        code="COS-M1",
        name="Suit",
        period="modern",
        cost_cents=3000,
        condition="fair",
    )
    values = costume_value_by_period(db)
    assert values[0]["period"] == "victorian"
    assert values[0]["value_share_bp"] == 7500


def test_prop_shortage(db: sqlite3.Connection, production: Production) -> None:
    prop = seed_row(db, "props", code="PROP-LAMP", name="Lamp", quantity=2)
    seed_row(
        db,
        "prop_assignments",
        prop_id=prop,
        production_id=production.id,
        quantity=5,
        status="reserved",
    )
    shortage = prop_shortage_by_production(db)
    assert shortage[0]["over_reserved"] == 3
    assert shortage[0]["shortage_bp"] == 6000


def test_prop_condition_value(db: sqlite3.Connection) -> None:
    seed_row(
        db,
        "props",
        code="PROP-VASE",
        name="Vase",
        quantity=2,
        condition="damaged",
        replacement_cost_cents=1500,
    )
    values = prop_condition_value(db)
    assert values[0]["replacement_cents"] == 3000
    assert values[0]["value_share_bp"] == 10000


def test_prop_location_value(db: sqlite3.Connection) -> None:
    seed_row(
        db,
        "props",
        code="PROP-SOFA",
        name="Sofa",
        quantity=1,
        location="Store A",
        replacement_cost_cents=90000,
    )
    seed_row(
        db,
        "props",
        code="PROP-LAMP",
        name="Lamp",
        quantity=3,
        location="Store B",
        replacement_cost_cents=10000,
    )
    places = prop_location_value(db)
    assert places[0]["location"] == "Store A"
    assert places[0]["value_share_bp"] == 7500


def test_costume_condition_value(db: sqlite3.Connection) -> None:
    seed_row(
        db,
        "costumes",
        code="COS-GOWN",
        name="Gown",
        condition="good",
        cleaning_state="needs_cleaning",
        cost_cents=30000,
    )
    seed_row(
        db,
        "costumes",
        code="COS-CAPE",
        name="Cape",
        condition="worn",
        cleaning_state="clean",
        cost_cents=10000,
    )
    wardrobe = costume_condition_value(db)
    assert wardrobe[0]["condition"] == "good"
    assert wardrobe[0]["value_share_bp"] == 7500
    assert wardrobe[0]["awaiting_cleaning"] == 1


def test_fitting_due_pressure(db: sqlite3.Connection) -> None:
    opera = make_production(db, code="PROD-OPERA", title="Opera")
    gown = seed_row(db, "costumes", code="COS-OPERA", name="Opera gown")
    wearer = make_person(db, code="PER-SINGER", name="Sue Singer")
    for status, due in (
        ("alterations", "2027-02-20"),
        ("scheduled", "2027-03-10"),
        ("fitted", "2027-03-12"),
        ("scheduled", "2027-03-15"),
    ):
        seed_row(
            db,
            "costume_fittings",
            costume_id=gown,
            person_id=wearer.id,
            production_id=opera.id,
            fitting_on="2027-02-15",
            status=status,
            due_on=due,
        )
    pressure = fitting_due_pressure(db, as_of="2027-03-01")
    assert pressure[0]["open_fittings"] == 4
    assert pressure[0]["overdue_bp"] == 2500
