"""Utility meters and readings."""

from __future__ import annotations

import sqlite3

from conftest import act
from promptbook.utilities import (
    UtilityMeter,
    get_meter,
    install_meter,
    list_meters,
    list_readings,
    record_reading,
)


def _stage_meter(conn: sqlite3.Connection) -> UtilityMeter:
    return act(
        install_meter,
        conn,
        code="MTR-STAGE-ELEC",
        kind="electricity",
        unit="kWh",
        supplier="City Power",
        account_reference="ACC-100",
    )


def test_reading_derives_usage(db: sqlite3.Connection) -> None:
    meter = _stage_meter(db)
    assert meter.active
    first = act(
        record_reading,
        db,
        meter.id,
        read_on="2027-01-31",
        reading_value=1200,
        cost_cents="180.00",
    )
    assert first.usage_units == 1200
    assert first.cost_cents == 18000
    second = act(
        record_reading,
        db,
        meter.id,
        read_on="2027-02-28",
        reading_value=1450,
        cost_cents="37.50",
    )
    assert second.usage_units == 250
    refreshed = get_meter(db, meter.id)
    assert refreshed.last_reading == 1450
    assert refreshed.last_read_on == "2027-02-28"
    assert list_readings(db, meter.id).total == 2
