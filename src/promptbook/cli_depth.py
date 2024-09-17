"""CLI leaves for depth families: commissions first."""

from __future__ import annotations

from promptbook import commissions
from promptbook.cli_register import child_leaves, stateful_leaves
from promptbook.cli_report_leaves import (
    action_leaf,
    as_of_report_leaf,
    plain_report_leaf,
)
from promptbook.cli_specs import CODE, NOTES, ArgSpec, Leaf

_COMMISSION: tuple[ArgSpec, ...] = (
    CODE,
    ("title", "text", None),
    ("writer", "text", None),
    ("fee_cents", "text", None),
    NOTES,
)

COMMISSION_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="commission",
    specs=_COMMISSION,
    creator=commissions.create_commission,
    lister=commissions.list_commissions,
    getter=commissions.get_commission,
    updater=commissions.update_commission,
    statuses=commissions.COMMISSION_STATUSES,
    setter=commissions.set_commission_status,
    list_fields=("id", "code", "title", "writer", "fee_cents", "paid_cents", "status"),
    add_specs=(
        ("production_id", "int", None),
        ("commissioned_on", "text", None),
        ("delivery_due_on", "text", None),
    ),
    add_required=("code", "title", "writer"),
    extra=(
        plain_report_leaf(
            "pipeline",
            "commissions by status",
            commissions.commission_pipeline,
            ("status", "commissions", "fee_cents", "paid_cents", "unpaid_cents"),
        ),
        as_of_report_leaf(
            "delivery-risk",
            "undelivered commissions due soon",
            commissions.delivery_risk,
            ("commission_id", "code", "writer", "delivery_due_on", "days_left"),
        ),
    ),
)
