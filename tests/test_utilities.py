"""Utility meters and readings."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, raises_code
from promptbook.analytics_archive import utility_cost_by_venue
from promptbook.utilities import (
    UtilityMeter,
    get_meter,
    install_meter,
    list_meters,
    list_readings,
    meters_by_kind,
    record_reading,
    set_meter_status,
    set_reading_status,
    update_meter,
    update_reading,
    usage_by_supplier,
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


def test_meter_guards_and_reports(db: sqlite3.Connection) -> None:
    meter = _stage_meter(db)
    reading = act(
        record_reading,
        db,
        meter.id,
        read_on="2027-01-31",
        reading_value=900,
        cost_cents="90.00",
    )
    with raises_code("meter_rollback"):
        act(record_reading, db, meter.id, read_on="2027-02-28", reading_value=800)
    with raises_code("reading_out_of_order"):
        act(record_reading, db, meter.id, read_on="2027-01-15", reading_value=950)
    disputed = act(set_reading_status, db, reading.id, status="disputed")
    assert disputed.disputed
    with raises_code("meter_disputed_reading"):
        act(set_meter_status, db, meter.id, status="retired")
    settled = act(set_reading_status, db, reading.id, status="settled")
    assert settled.status == "settled"
    renamed = act(update_meter, db, meter.id, supplier="City Power North")
    assert renamed.supplier == "City Power North"
    noted = act(update_reading, db, reading.id, notes="supplier agreed")
    assert noted.notes == "supplier agreed"
    retired = act(set_meter_status, db, meter.id, status="retired")
    assert not retired.active
    with raises_code("meter_retired"):
        act(record_reading, db, meter.id, read_on="2027-03-31", reading_value=1000)
    kinds = meters_by_kind(db)
    assert kinds[0]["kind"] == "electricity"
    assert kinds[0]["active_meters"] == 0
    suppliers = usage_by_supplier(db)
    assert suppliers[0]["usage_units"] == 900
    costs = utility_cost_by_venue(db)
    assert costs[0]["venue_code"] == "unassigned"
    assert costs[0]["cost_cents"] == 9000
    assert list_meters(db, status="retired").total == 1


def test_utilities_cli_flow(cli: CliRunner) -> None:
    meter = cli.ok(
        "utility-meters",
        "add",
        "--code",
        "MTR-CLI",
        "--kind",
        "gas",
        "--unit",
        "m3",
        "--supplier",
        "City Gas",
    )
    meter_id = str(meter["id"])
    reading = cli.ok(
        "meter-readings",
        "add",
        "--id",
        meter_id,
        "--read-on",
        "2027-01-31",
        "--reading-value",
        "500",
        "--cost-cents",
        "60.00",
    )
    assert reading["usage_units"] == 500
    assert reading["cost_cents"] == 6000
    kinds = cli.ok("utility-meters", "by-kind")
    assert kinds["items"][0]["kind"] == "gas"
    suppliers = cli.ok("meter-readings", "by-supplier")
    assert suppliers["items"][0]["supplier"] == "City Gas"
    costs = cli.ok("analytics", "utility-cost")
    assert costs["items"][0]["cost_cents"] == 6000
    listed = cli.ok("utility-meters", "list", "--status", "active")
    assert listed["total"] == 1
    retired = cli.ok("utility-meters", "status", "--id", meter_id, "--status", "retired")
    assert retired["status"] == "retired"
