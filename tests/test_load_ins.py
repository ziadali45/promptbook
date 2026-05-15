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
