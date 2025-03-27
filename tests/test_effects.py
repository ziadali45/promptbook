"""Special effects and safety checks."""

from __future__ import annotations

import sqlite3

from conftest import act, make_production, raises_code
from promptbook.effects import (
    SpecialEffect,
    fire_effect,
    plan_effect,
    schedule_check,
    set_check_status,
    set_effect_status,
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
