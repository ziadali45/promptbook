"""Wig stock and wig fittings."""

from __future__ import annotations

import sqlite3

from conftest import act, make_production, raises_code
from promptbook.wigs import (
    Wig,
    add_wig,
    get_wig,
    list_wigs,
    set_wig_status,
    update_wig,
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
