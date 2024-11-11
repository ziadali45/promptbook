"""CLI leaves for purchase orders and lines."""

from __future__ import annotations

from promptbook import procurement
from promptbook.cli_register import child_leaves, stateful_leaves
from promptbook.cli_report_leaves import (
    action_leaf,
    as_of_report_leaf,
    plain_report_leaf,
)
from promptbook.cli_specs import CODE, NOTES, ArgSpec, Leaf

_ORDER: tuple[ArgSpec, ...] = (CODE, ("supplier", "text", None), NOTES)

ORDER_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="purchase order",
    specs=_ORDER,
    creator=procurement.create_order,
    lister=procurement.list_orders,
    getter=procurement.get_order,
    updater=procurement.update_order,
    statuses=procurement.ORDER_STATUSES,
    setter=procurement.set_order_status,
    list_fields=("id", "code", "supplier", "total_cents", "needed_on", "status"),
    add_specs=(
        ("production_id", "int", None),
        ("ordered_on", "text", None),
        ("needed_on", "text", None),
    ),
    add_required=("code", "supplier"),
    extra=(
        action_leaf(
            "approve",
            "approve a draft purchase order",
            procurement.approve_order,
            (("approved_by", "text", None),),
        ),
        plain_report_leaf(
            "suppliers",
            "spend by supplier",
            procurement.spend_by_supplier,
            ("supplier", "orders", "total_cents", "committed_cents"),
        ),
        as_of_report_leaf(
            "overdue",
            "orders past their needed date",
            procurement.overdue_orders,
            ("order_id", "code", "supplier", "needed_on", "days_overdue"),
        ),
    ),
)

_LINE: tuple[ArgSpec, ...] = (
    ("description", "text", None),
    ("quantity", "int", None),
    ("unit_price_cents", "text", None),
    NOTES,
)

ORDER_LINE_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="purchase order line",
    specs=_LINE,
    creator=procurement.add_line,
    lister=procurement.list_lines,
    getter=procurement.get_line,
    updater=procurement.update_line,
    list_fields=(
        "id",
        "description",
        "quantity",
        "received_quantity",
        "unit_price_cents",
        "status",
    ),
    add_required=("description",),
    extra=(
        action_leaf(
            "receive",
            "receive goods against a line",
            procurement.receive_line,
            (("quantity", "int", None),),
        ),
    ),
)
