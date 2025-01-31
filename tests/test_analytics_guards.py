"""Analytics guards refuse bad windows, limits, and horizons."""

from __future__ import annotations

import sqlite3

import pytest

from conftest import raises_code
from promptbook.analytics_audience import membership_renewal_forecast
from promptbook.analytics_boxoffice import sellout_forecast
from promptbook.analytics_finance import period_comparison
from promptbook.analytics_marketing import campaign_return, press_outlet_yield
from promptbook.analytics_production import budget_forecast
from promptbook.analytics_sales import performance_fill_ranking
from promptbook.analytics_touring import tour_gap_days
from promptbook.analytics_workforce import contract_expiry_horizon, late_arrival_rate


@pytest.mark.parametrize(
    "call",
    [
        lambda db: campaign_return(db, limit=0),
        lambda db: tour_gap_days(db, limit=501),
        lambda db: late_arrival_rate(db, since="2027-03-01", until="2027-03-31", limit=-1),
        lambda db: press_outlet_yield(db, since="2027-03-01", until="2027-03-31", limit=0),
        lambda db: performance_fill_ranking(db, since="2027-03-01", until="2027-03-31", limit=9999),
    ],
)
def test_limit_guards(db: sqlite3.Connection, call: object) -> None:
    with raises_code("limit_invalid"):
        call(db)  # type: ignore[operator]


def test_horizon_guards(db: sqlite3.Connection) -> None:
    with raises_code("horizon_invalid"):
        contract_expiry_horizon(db, as_of="2027-03-01", horizon_days=0)
    with raises_code("horizon_invalid"):
        membership_renewal_forecast(db, as_of="2027-03-01", horizon_days=731)


def test_missing_record_forecasts(db: sqlite3.Connection) -> None:
    with raises_code("performance_not_found"):
        sellout_forecast(db, 424242, as_of="2027-03-01")
    with raises_code("production_not_found"):
        budget_forecast(db, 424242, as_of="2027-03-01")


def test_period_comparison_window_guard(db: sqlite3.Connection) -> None:
    with raises_code("window_inverted"):
        period_comparison(
            db,
            since="2027-03-31",
            until="2027-03-01",
            prior_since="2027-02-01",
            prior_until="2027-02-28",
        )
