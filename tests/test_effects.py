"""Special effects and safety checks."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, make_production, raises_code
from promptbook.analytics_season import effect_risk_by_production
from promptbook.effects import (
    SpecialEffect,
    checks_by_result,
    effects_by_kind,
    fire_effect,
    get_effect,
    list_checks,
    list_effects,
    plan_effect,
    schedule_check,
    set_check_status,
    set_effect_status,
    update_check,
    update_effect,
)


def _flash_pot(conn: sqlite3.Connection) -> SpecialEffect:
    hamlet = make_production(conn)
    return act(
        plan_effect,
        conn,
        code="FX-FLASH",
        name="Flash pot",
        kind="pyro",
        production_id=hamlet.id,
        operator_name="Pat Pyro",
        licence_expires_on="2027-12-31",
        unit_cost_cents=4500,
    )


def test_effect_approval_and_firing(db: sqlite3.Connection) -> None:
    flash_pot = _flash_pot(db)
    assert flash_pot.status == "planned"
    with raises_code("effect_not_approved"):
        act(fire_effect, db, flash_pot.id, fired_on="2027-03-01")
    act(set_effect_status, db, flash_pot.id, status="approved")
    with raises_code("effect_check_required"):
        act(fire_effect, db, flash_pot.id, fired_on="2027-03-01")
    safety_check = act(
        schedule_check,
        db,
        flash_pot.id,
        checker="Sam Safety",
        checked_on="2027-02-28",
        result="passed",
        exclusion_metres=6,
    )
    act(set_check_status, db, safety_check.id, status="completed")
    fired = act(fire_effect, db, flash_pot.id, fired_on="2027-03-01")
    assert fired.fired_count == 1
    assert fired.spent_cents == 4500
    assert fired.average_cost_cents == 4500


def test_effect_guards_and_reports(db: sqlite3.Connection) -> None:
    unnamed = act(plan_effect, db, code="FX-SMOKE", name="Smoke", kind="smoke")
    with raises_code("effect_operator_required"):
        act(set_effect_status, db, unnamed.id, status="approved")
    flash_pot = _flash_pot(db)
    pending_check = act(
        schedule_check, db, flash_pot.id, checker="Sam Safety", checked_on="2027-02-28"
    )
    with raises_code("effect_check_result_required"):
        act(set_check_status, db, pending_check.id, status="completed")
    with raises_code("effect_checks_pending"):
        act(set_effect_status, db, flash_pot.id, status="retired")
    act(update_check, db, pending_check.id, result="failed")
    act(set_check_status, db, pending_check.id, status="completed")
    act(set_effect_status, db, flash_pot.id, status="approved")
    with raises_code("effect_licence_expired"):
        act(fire_effect, db, flash_pot.id, fired_on="2028-01-02")
    assert get_effect(db, flash_pot.id).fired_count == 0
    assert list_effects(db, status="approved").total == 1
    assert list_checks(db, flash_pot.id, status="completed").total == 1
    kind_rows = effects_by_kind(db)
    assert {row["kind"] for row in kind_rows} == {"pyro", "smoke"}
    assert checks_by_result(db)[0]["result"] == "failed"
    risk_rows = effect_risk_by_production(db)
    assert risk_rows[0]["unchecked_approved"] == 1
    renamed = act(update_effect, db, flash_pot.id, name="Flash pot")
    assert renamed.code == "FX-FLASH"


def test_effect_cli_round_trip(cli: CliRunner) -> None:
    effect = cli.ok(
        "special-effects",
        "add",
        "--code",
        "FX-CLI",
        "--name",
        "Cli flash",
        "--kind",
        "pyro",
        "--operator-name",
        "Pat Pyro",
        "--licence-expires-on",
        "2027-12-31",
        "--unit-cost-cents",
        "45.00",
    )
    check = cli.ok(
        "effect-checks",
        "add",
        "--id",
        str(effect["id"]),
        "--checker",
        "Sam Safety",
        "--checked-on",
        "2027-02-28",
        "--result",
        "passed",
        "--exclusion-metres",
        "6",
    )
    cli.ok("effect-checks", "status", "--id", str(check["id"]), "--status", "completed")
    cli.ok("special-effects", "status", "--id", str(effect["id"]), "--status", "approved")
    fired = cli.ok("special-effects", "fire", "--id", str(effect["id"]), "--fired-on", "2027-03-01")
    assert fired["fired_count"] == 1
    assert fired["spent_cents"] == 4500
    by_kind = cli.ok("special-effects", "by-kind")
    assert by_kind["items"][0]["kind"] == "pyro"
    by_result = cli.ok("effect-checks", "by-result")
    assert by_result["items"][0]["result"] == "passed"
    risk = cli.ok("analytics", "effect-risk")
    assert risk["items"] == []
