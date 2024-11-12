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


def test_lines_keep_order_total_current(db: sqlite3.Connection) -> None:
    timber = _draft(db)
    planks = act(
        add_line,
        db,
        timber.id,
        description="Stage planks",
        quantity=10,
        unit_price_cents=1500,
    )
    act(
        add_line,
        db,
        timber.id,
        description="Screws",
        quantity=4,
        unit_price_cents=250,
    )
    assert planks.line_total_cents == 15000
    approved = act(approve_order, db, timber.id, approved_by="Sam Manager")
    assert approved.total_cents == 16000
    assert approved.approved_by == "Sam Manager"
    with raises_code("order_not_draft"):
        act(add_line, db, timber.id, description="Late extra")
    assert len(list_lines(db, timber.id).items) == 2


def test_approval_guards(db: sqlite3.Connection) -> None:
    timber = _draft(db)
    with raises_code("order_empty"):
        act(approve_order, db, timber.id, approved_by="Sam Manager")
    act(
        add_line,
        db,
        timber.id,
        description="Paint",
        quantity=2,
        unit_price_cents=3000,
    )
    with raises_code("order_approver_required"):
        act(approve_order, db, timber.id, approved_by="  ")
    with raises_code("order_approve_via_approve"):
        act(set_order_status, db, timber.id, status="approved")
    with raises_code("order_window_invalid"):
        act(
            create_order,
            db,
            code="PO-BACKWARD",
            supplier="Backwards Co",
            ordered_on="2027-02-10",
            needed_on="2027-02-01",
        )


def test_receipt_never_passes_quantity(db: sqlite3.Connection) -> None:
    timber = _draft(db)
    planks = act(
        add_line,
        db,
        timber.id,
        description="Stage planks",
        quantity=10,
        unit_price_cents=1500,
    )
    with raises_code("order_not_receivable"):
        act(receive_line, db, planks.id, quantity=1)
    act(approve_order, db, timber.id, approved_by="Sam Manager")
    with raises_code("receipt_over_quantity"):
        act(receive_line, db, planks.id, quantity=11)
    part = act(receive_line, db, planks.id, quantity=6)
    assert part.status == "part_received"
    assert part.outstanding_quantity == 4
    complete = act(receive_line, db, planks.id, quantity=4)
    assert complete.status == "complete"
    supplier_rows = spend_by_supplier(db)
    assert supplier_rows[0]["total_cents"] == 15000
    assert supplier_rows[0]["committed_cents"] == 0


def test_overdue_orders_report(db: sqlite3.Connection) -> None:
    timber = _draft(db)
    act(
        add_line,
        db,
        timber.id,
        description="Stage planks",
        quantity=2,
        unit_price_cents=1500,
    )
    act(approve_order, db, timber.id, approved_by="Sam Manager")
    overdue = overdue_orders(db, as_of="2027-02-25")
    assert overdue[0]["code"] == "PO-TIMBER"
    assert overdue[0]["days_overdue"] == 5
    assert overdue_orders(db, as_of="2027-02-20") == []


def test_purchase_order_cli_round_trip(cli: CliRunner) -> None:
    order = cli.ok(
        "purchase-orders",
        "add",
        "--code",
        "PO-CLI",
        "--supplier",
        "Cli Supplier",
        "--needed-on",
        "2027-02-20",
    )
    line = cli.ok(
        "purchase-order-lines",
        "add",
        "--id",
        str(order["id"]),
        "--description",
        "Cli timber",
        "--quantity",
        "5",
        "--unit-price-cents",
        "20.00",
    )
    approved = cli.ok(
        "purchase-orders",
        "approve",
        "--id",
        str(order["id"]),
        "--approved-by",
        "Sam Manager",
    )
    assert approved["total_cents"] == 10000
    received = cli.ok(
        "purchase-order-lines",
        "receive",
        "--id",
        str(line["id"]),
        "--quantity",
        "5",
    )
    assert received["status"] == "complete"
    suppliers = cli.ok("purchase-orders", "suppliers")
    assert suppliers["items"][0]["supplier"] == "Cli Supplier"
