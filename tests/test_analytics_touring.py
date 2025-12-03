"""Touring analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import make_production, seed_row
from promptbook.analytics_touring import (
    accommodation_night_cost,
    freight_by_carrier,
    freight_exposure,
    guarantee_coverage,
    lodging_by_stop,
    per_diem_exposure,
    tour_gap_days,
    tour_stop_economics,
    travel_cost_by_mode,
)
from promptbook.people import Person


def test_tour_stop_economics(db: sqlite3.Connection) -> None:
    production = make_production(db, code="PROD-STOPS", title="Stop Economics")
    tour = seed_row(db, "tours", production_id=production.id, code="TOUR-1", name="Spring")
    seed_row(
        db,
        "tour_stops",
        tour_id=tour,
        city="Leeds",
        arrives_on="2027-04-01",
        departs_on="2027-04-03",
        guarantee_cents=10000,
        split_bp=5000,
        box_office_cents=30000,
        status="planned",
    )
    rows = tour_stop_economics(db)
    assert rows[0]["company_share_cents"] == 15000
    assert rows[0]["guarantee_bp"] == 3333


def test_travel_cost_by_mode(db: sqlite3.Connection) -> None:
    production = make_production(db, code="PROD-TRAVEL", title="Travel Modes")
    tour = seed_row(db, "tours", production_id=production.id, code="TOUR-2", name="Autumn")
    seed_row(
        db,
        "travel_legs",
        tour_id=tour,
        from_place="Home",
        to_place="Leeds",
        mode="coach",
        departs_on="2027-04-01",
        passengers=20,
        cost_cents=10000,
        status="booked",
    )
    rows = travel_cost_by_mode(db, since="2027-04-01", until="2027-04-30")
    assert rows[0]["cost_per_passenger_cents"] == 500
    assert rows[0]["legs"] == 1


def test_lodging_by_stop(db: sqlite3.Connection) -> None:
    production = make_production(db, code="PROD-LODGE", title="Lodging")
    tour = seed_row(db, "tours", production_id=production.id, code="TOUR-3", name="Winter")
    stop = seed_row(
        db,
        "tour_stops",
        tour_id=tour,
        city="York",
        arrives_on="2027-05-01",
        departs_on="2027-05-04",
    )
    seed_row(
        db,
        "accommodation",
        tour_stop_id=stop,
        property="Inn",
        rooms=2,
        checkin_on="2027-05-01",
        checkout_on="2027-05-04",
        rate_cents=8000,
        status="reserved",
    )
    stays = lodging_by_stop(db)
    assert stays[0]["room_nights"] == 6
    assert stays[0]["lodging_cents"] == 48000
    assert stays[0]["cost_per_night_cents"] == 8000


def test_per_diem_exposure(db: sqlite3.Connection, person: Person) -> None:
    production = make_production(db, code="PROD-DIEM", title="Per Diems")
    tour = seed_row(db, "tours", production_id=production.id, code="TOUR-4", name="Spring")
    seed_row(
        db,
        "per_diems",
        tour_id=tour,
        person_id=person.id,
        starts_on="2027-04-01",
        ends_on="2027-04-03",
        rate_cents=2500,
        status="accrued",
    )
    exposure = per_diem_exposure(db)
    assert exposure[0]["liability_cents"] == 7500
    assert exposure[0]["share_bp"] == 10000


def test_freight_exposure(db: sqlite3.Connection) -> None:
    production = make_production(db, code="PROD-FREIGHT", title="Freight")
    tour = seed_row(db, "tours", production_id=production.id, code="TOUR-5", name="North")
    seed_row(
        db,
        "freight",
        tour_id=tour,
        description="Set",
        carrier="Haul",
        weight_kg=200,
        cost_cents=10000,
        status="booked",
    )
    freight = freight_exposure(db)
    assert freight[0]["cost_per_kg_cents"] == 50
    assert freight[0]["shipments"] == 1


def test_tour_gap_days(db: sqlite3.Connection) -> None:
    production = make_production(db, code="PROD-GAPS", title="Tour Gaps")
    tour = seed_row(db, "tours", production_id=production.id, code="TOUR-6", name="East")
    seed_row(
        db,
        "tour_stops",
        tour_id=tour,
        city="York",
        arrives_on="2027-04-01",
        departs_on="2027-04-03",
    )
    seed_row(
        db,
        "tour_stops",
        tour_id=tour,
        city="Hull",
        arrives_on="2027-04-12",
        departs_on="2027-04-14",
    )
    gaps = tour_gap_days(db)
    assert gaps[0]["gap_days"] == 9
    assert gaps[0]["long_gap"] is True


def test_guarantee_coverage_flags_shortfall(db: sqlite3.Connection) -> None:
    touring = make_production(db, code="PROD-TOUR", title="Road Show")
    tour = seed_row(db, "tours", production_id=touring.id, code="TOUR-G", name="Guarantees")
    seed_row(
        db,
        "tour_stops",
        tour_id=tour,
        city="York",
        arrives_on="2027-05-01",
        departs_on="2027-05-02",
        guarantee_cents=200000,
        box_office_cents=150000,
        status="played",
    )
    stops = guarantee_coverage(db)
    assert stops[0]["covered"] is False
    assert stops[0]["coverage_bp"] == 7500
    assert stops[0]["headroom_cents"] == -50000


def test_accommodation_night_cost(db: sqlite3.Connection) -> None:
    road = make_production(db, code="PROD-ROAD", title="Road Show")
    tour = seed_row(db, "tours", production_id=road.id, code="TOUR-H", name="Hotels")
    stop = seed_row(
        db,
        "tour_stops",
        tour_id=tour,
        city="York",
        arrives_on="2027-05-01",
        departs_on="2027-05-04",
    )
    seed_row(
        db,
        "accommodation",
        tour_stop_id=stop,
        property="Inn",
        rooms=2,
        checkin_on="2027-05-01",
        checkout_on="2027-05-04",
        rate_cents=9000,
        status="confirmed",
    )
    stays = accommodation_night_cost(db)
    assert stays[0]["room_nights"] == 6
    assert stays[0]["spend_cents"] == 54000
    assert stays[0]["per_night_cents"] == 9000


def test_freight_by_carrier(db: sqlite3.Connection) -> None:
    road = make_production(db, code="PROD-FREIGHT", title="Freight Show")
    tour = seed_row(db, "tours", production_id=road.id, code="TOUR-F", name="Freight")
    seed_row(
        db,
        "freight",
        tour_id=tour,
        description="Set",
        carrier="HaulCo",
        weight_kg=800,
        cost_cents=30000,
        status="in_transit",
    )
    seed_row(
        db,
        "freight",
        tour_id=tour,
        description="Props",
        carrier="VanCo",
        weight_kg=100,
        cost_cents=10000,
        status="booked",
    )
    carriers = freight_by_carrier(db)
    assert carriers[0]["carrier"] == "HaulCo"
    assert carriers[0]["cost_share_bp"] == 7500
    assert carriers[0]["in_transit"] == 1
