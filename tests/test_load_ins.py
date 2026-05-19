"""Load-ins: planning clashes and completion flow."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, refuses

from promptbook.load_ins import advance_load_in, load_in_summary, plan_load_in
from promptbook.productions import Production
from promptbook.venues import create_venue


def test_load_in_summary(db: sqlite3.Connection, show: Production) -> None:
    grand = act(
        create_venue,
        db,
        code="VEN-LOAD",
        name="Grand",
        capacity=400,
    )
    monday = act(
        plan_load_in,
        db,
        show.id,
        grand.id,
        load_in_on="2027-02-24",
        crew_size=12,
        truck_count=3,
    )
    refuses(
        "load_in_clash",
        plan_load_in,
        db,
        show.id,
        grand.id,
        load_in_on="2027-02-24",
    )
    refuses("load_in_not_arrived", advance_load_in, db, monday.id, complete=True)
    act(advance_load_in, db, monday.id)
    refuses("load_in_not_planned", advance_load_in, db, monday.id)
    act(advance_load_in, db, monday.id, complete=True)
    summary = load_in_summary(db, show.id)
    assert summary["load_ins"] == 1
    assert summary["complete"] == 1
    assert summary["crew_total"] == 12
    assert summary["trucks_total"] == 3
    assert summary["complete_bp"] == 10000
