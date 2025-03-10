"""Wig stock and wig fittings."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, make_person, make_production, raises_code
from promptbook.analytics_season import wig_readiness_by_production
from promptbook.wigs import (
    Wig,
    add_wig,
    fittings_by_production,
    get_wig,
    list_fittings,
    list_wigs,
    schedule_fitting,
    set_fitting_status,
    set_wig_status,
    update_wig,
    wig_stock_by_style,
)


def _powdered_wig(conn: sqlite3.Connection) -> Wig:
    return act(
        add_wig,
        conn,
        code="WIG-POWDER",
        name="Powdered court wig",
        style="court",
        colour="white",
        length_cm=45,
        cost_cents=85000,
    )


def test_wig_stock_lifecycle(db: sqlite3.Connection) -> None:
    court_wig = _powdered_wig(db)
    assert court_wig.status == "in_stock"
    assert court_wig.wearable
    with raises_code("wig_unassigned"):
        act(set_wig_status, db, court_wig.id, status="in_use")
    hamlet = make_production(db)
    assigned = act(update_wig, db, court_wig.id, name="Powdered court wig")
    assert assigned.id == court_wig.id
    assert get_wig(db, court_wig.id).code == "WIG-POWDER"
    assert list_wigs(db, status="in_stock").total == 1
    assert hamlet.code == "PROD-HAMLET"


def test_fitting_flow_and_retire_guard(db: sqlite3.Connection) -> None:
    court_wig = _powdered_wig(db)
    performer = make_person(db)
    hamlet = make_production(db)
    first_fitting = act(
        schedule_fitting,
        db,
        court_wig.id,
        person_id=performer.id,
        production_id=hamlet.id,
        fitting_on="2027-02-20",
        head_circumference_mm=570,
        fee_cents=12000,
    )
    assert first_fitting.open_fitting
    with raises_code("wig_has_open_fittings"):
        act(set_wig_status, db, court_wig.id, status="retired")
    fitted = act(set_fitting_status, db, first_fitting.id, status="fitted")
    assert fitted.status == "fitted"
    adjusted = act(set_fitting_status, db, first_fitting.id, status="adjusted")
    assert adjusted.status == "adjusted"
    assert list_fittings(db, court_wig.id, status="adjusted").total == 1
    act(set_wig_status, db, court_wig.id, status="cleaning")
    with raises_code("wig_not_wearable"):
        act(set_fitting_status, db, first_fitting.id, status="fitted")


def test_wig_reports_and_readiness(db: sqlite3.Connection) -> None:
    hamlet = make_production(db)
    court_wig = act(
        add_wig,
        db,
        code="WIG-COURT",
        name="Court wig",
        style="court",
        production_id=hamlet.id,
        cost_cents=60000,
    )
    act(add_wig, db, code="WIG-PLAIN", name="Plain wig", style="court", cost_cents=20000)
    performer = make_person(db)
    act(
        schedule_fitting,
        db,
        court_wig.id,
        person_id=performer.id,
        production_id=hamlet.id,
        fitting_on="2027-02-21",
        fee_cents=9000,
    )
    style_rows = wig_stock_by_style(db)
    assert style_rows[0]["style"] == "court"
    assert style_rows[0]["wigs"] == 2
    assert style_rows[0]["cost_cents"] == 80000
    fitting_rows = fittings_by_production(db)
    assert fitting_rows[0]["production_code"] == "PROD-HAMLET"
    assert fitting_rows[0]["scheduled"] == 1
    readiness = wig_readiness_by_production(db)
    assert readiness[0]["wearable_bp"] == 10000


def test_wig_cli_round_trip(cli: CliRunner) -> None:
    cli_wig = cli.ok(
        "wigs",
        "add",
        "--code",
        "WIG-CLI",
        "--name",
        "Cli wig",
        "--style",
        "bob",
        "--cost-cents",
        "250.00",
    )
    assert cli_wig["cost_cents"] == 25000
    person = cli.ok("people", "add", "--code", "PER-CLI", "--name", "Cli Person", "--kind", "actor")
    fitting = cli.ok(
        "wig-fittings",
        "add",
        "--id",
        str(cli_wig["id"]),
        "--person-id",
        str(person["id"]),
        "--fitting-on",
        "2027-02-22",
        "--fee-cents",
        "40.00",
    )
    assert fitting["status"] == "scheduled"
    fitted = cli.ok("wig-fittings", "status", "--id", str(fitting["id"]), "--status", "fitted")
    assert fitted["status"] == "fitted"
    by_style = cli.ok("wigs", "by-style")
    assert by_style["items"][0]["style"] == "bob"
    readiness = cli.ok("analytics", "wig-readiness")
    assert readiness["items"] == []
