"""Box-office analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import make_performance, raises_code, seed_row
from promptbook.analytics_boxoffice import (
    complimentary_share,
    repeat_buyer_rate,
    sellout_forecast,
    weekday_demand,
)
from promptbook.analytics_sales import (
    advance_sales_pace,
    capacity_by_production,
    performance_fill_ranking,
    price_band_sales,
    refund_rate_by_production,
    sales_by_channel,
    ticket_type_mix,
    venue_fill,
)


def _sale(db: sqlite3.Connection, perf: int, qty: int, status: str = "confirmed") -> None:
    kind = seed_row(db, "ticket_types", performance_id=perf, code=f"T{qty}{status}", name="Seat")
    seed_row(
        db,
        "ticket_sales",
        performance_id=perf,
        ticket_type_id=kind,
        quantity=qty,
        unit_price_cents=1000,
        total_cents=qty * 1000,
        status=status,
        sold_on="2027-02-20",
    )


def test_capacity_fill_share(db: sqlite3.Connection) -> None:
    production, perf = make_performance(db, capacity=10)
    _sale(db, perf, 4)
    _sale(db, perf, 3, status="refunded")
    rows = capacity_by_production(db, since="2027-03-01", until="2027-03-31")
    assert rows[0]["sales_production"] == production
    assert rows[0]["seats_offered"] == 10
    assert rows[0]["seats_sold"] == 4
    assert rows[0]["fill_bp"] == 4000
    assert capacity_by_production(db, since="2027-04-01", until="2027-04-30") == []
    with raises_code("window_inverted"):
        capacity_by_production(db, since="2027-03-31", until="2027-03-01")


def test_sales_by_channel(db: sqlite3.Connection) -> None:
    _production, perf = make_performance(db, capacity=20)
    _sale(db, perf, 6)
    _sale(db, perf, 2, status="refunded")
    rows = sales_by_channel(db, since="2027-02-01", until="2027-02-28")
    assert rows[0]["channel"] == "box_office"
    assert rows[0]["seats"] == 6
    assert rows[0]["revenue_cents"] == 6000
    assert rows[0]["refunded_cents"] == 2000
    assert rows[0]["revenue_share_bp"] == 10000


def test_performance_fill_ranking(db: sqlite3.Connection) -> None:
    _production, perf = make_performance(db, capacity=8)
    _sale(db, perf, 6)
    rows = performance_fill_ranking(db, since="2027-03-01", until="2027-03-31")
    assert rows[0]["fill_bp"] == 7500
    assert rows[0]["seats_left"] == 2
    assert rows[0]["revenue_cents"] == 6000


def test_refund_rate(db: sqlite3.Connection) -> None:
    _production, perf = make_performance(db, capacity=20)
    _sale(db, perf, 8)
    _sale(db, perf, 2, status="refunded")
    rows = refund_rate_by_production(db, since="2027-02-01", until="2027-02-28")
    assert rows[0]["kept_cents"] == 8000
    assert rows[0]["refund_bp"] == 2000
    assert rows[0]["refund_orders"] == 1


def test_ticket_type_mix(db: sqlite3.Connection) -> None:
    _production, perf = make_performance(db, capacity=20)
    _sale(db, perf, 5)
    mix = ticket_type_mix(db, since="2027-03-01", until="2027-03-31")
    assert mix[0]["seats"] == 5
    assert mix[0]["revenue_cents"] == 5000
    assert mix[0]["mix_bp"] == 10000


def test_advance_sales_pace(db: sqlite3.Connection) -> None:
    _production, perf = make_performance(db, capacity=20)
    _sale(db, perf, 3)
    pace = advance_sales_pace(db, since="2027-02-01", until="2027-02-28")
    assert pace[0]["sold_on"] == "2027-02-20"
    assert pace[0]["cumulative_cents"] == 3000


def test_venue_fill(db: sqlite3.Connection) -> None:
    _production, perf = make_performance(db, capacity=10)
    _sale(db, perf, 7)
    venues = venue_fill(db, since="2027-03-01", until="2027-03-31")
    assert venues[0]["name"] == "Grand"
    assert venues[0]["fill_bp"] == 7000


def test_price_band_sales(db: sqlite3.Connection) -> None:
    _production, perf = make_performance(db, capacity=20)
    _sale(db, perf, 4)
    bands = price_band_sales(db, since="2027-02-01", until="2027-02-28")
    assert bands[0]["price_band"] == "under_15"
    assert bands[0]["seats"] == 4


def test_sellout_forecast(db: sqlite3.Connection) -> None:
    _production, perf = make_performance(db, capacity=10)
    _sale(db, perf, 5)
    forecast = sellout_forecast(db, perf, as_of="2027-02-25")
    assert forecast["seats_left"] == 5
    assert forecast["projected_sellout_on"] is not None
    with raises_code("performance_not_found"):
        sellout_forecast(db, 9999, as_of="2027-02-25")


def test_repeat_buyer_rate(db: sqlite3.Connection) -> None:
    _production, perf = make_performance(db, capacity=20)
    kind = seed_row(db, "ticket_types", performance_id=perf, code="STD", name="Standard")
    for email in ("ada@example.org", "ada@example.org", "bob@example.org"):
        seed_row(
            db,
            "ticket_sales",
            performance_id=perf,
            ticket_type_id=kind,
            quantity=1,
            unit_price_cents=1000,
            total_cents=1000,
            buyer_email=email,
            status="confirmed",
            sold_on="2027-02-20",
        )
    result = repeat_buyer_rate(db, since="2027-02-01", until="2027-02-28")
    assert result["buyers"] == 2
    assert result["repeat_bp"] == 5000


def test_weekday_demand_names_saturday(db: sqlite3.Connection) -> None:
    # make_performance plays 2027-03-01, a Monday.
    _show, perf = make_performance(db, capacity=60)
    _sale(db, perf, 12)
    demand = weekday_demand(db, since="2027-03-01", until="2027-03-31")
    assert demand[0]["weekday"] == "Monday"
    assert demand[0]["seats_sold"] == 12
    assert demand[0]["seats_per_show"] == 12


def test_complimentary_share(db: sqlite3.Connection) -> None:
    _show, perf = make_performance(db, capacity=40)
    kind = seed_row(db, "ticket_types", performance_id=perf, code="STD", name="Standard")
    seed_row(
        db,
        "ticket_sales",
        performance_id=perf,
        ticket_type_id=kind,
        quantity=6,
        unit_price_cents=1000,
        total_cents=6000,
        status="confirmed",
        sold_on="2027-02-20",
    )
    seed_row(
        db,
        "ticket_sales",
        performance_id=perf,
        ticket_type_id=kind,
        quantity=2,
        unit_price_cents=0,
        total_cents=0,
        status="confirmed",
        sold_on="2027-02-20",
    )
    totals = complimentary_share(db, since="2027-02-01", until="2027-02-28")
    assert totals["comp_bp"] == 2500
    assert totals["paid_seats"] == 6
