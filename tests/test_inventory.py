"""Props and costumes: registers, assignments, fittings."""

from __future__ import annotations

import sqlite3

from conftest import (
    ACTOR,
    NOW,
    act,
    make_person,
    make_production,
    make_role,
    raises_code,
)
from promptbook.costumes import (
    cleaning_queue,
    cleaning_summary,
    costume_plot,
    create_costume,
    get_costume,
    list_costumes,
    list_fittings,
    schedule_fitting,
    set_fitting_status,
)
from promptbook.props import (
    assign_prop,
    condition_summary,
    create_prop,
    get_assignment,
    get_prop,
    list_assignments,
    list_props,
    prop_readiness,
    set_assignment_status,
)


def test_prop_register_and_assignment(db: sqlite3.Connection) -> None:
