"""Commissions and instalments."""

from __future__ import annotations

import sqlite3

from conftest import act, make_production, raises_code
from promptbook.commissions import (
    commission_pipeline,
    create_commission,
    delivery_risk,
    instalments_due,
    list_commissions,
    list_instalments,
    pay_instalment,
    schedule_instalment,
    set_commission_status,
    set_instalment_status,
)


def _brief(conn: sqlite3.Connection, **overrides: object) -> object:
    values: dict[str, object] = {
        "code": "COM-NEWPLAY",
        "title": "The Glass Orchard",
        "writer": "Mina Hart",
        "fee_cents": 120000,
        "commissioned_on": "2027-01-10",
        "delivery_due_on": "2027-06-01",
    }
    values.update(overrides)
    return act(create_commission, conn, **values)
