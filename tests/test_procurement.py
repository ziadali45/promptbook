"""Purchase orders, approval, and receipt."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, make_production, raises_code
from promptbook.procurement import (
    PurchaseOrder,
    add_line,
    approve_order,
    create_order,
    list_lines,
    overdue_orders,
    receive_line,
    set_order_status,
    spend_by_supplier,
)


def _draft(conn: sqlite3.Connection) -> PurchaseOrder:
    hamlet = make_production(conn)
    return act(
        create_order,
        conn,
        code="PO-TIMBER",
        supplier="Timber Yard",
        production_id=hamlet.id,
        ordered_on="2027-02-01",
        needed_on="2027-02-20",
    )
