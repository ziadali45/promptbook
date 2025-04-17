"""CLI leaves for legacy pledges and receipts."""

from __future__ import annotations

from promptbook import legacies
from promptbook.cli_register import child_leaves, stateful_leaves
from promptbook.cli_report_leaves import action_leaf, plain_report_leaf
from promptbook.cli_specs import CODE, NOTES, ArgSpec, Leaf

_PLEDGE: tuple[ArgSpec, ...] = (
    CODE,
    ("donor_name", "text", None),
    ("estimated_cents", "text", None),
    ("solicitor", "text", None),
    NOTES,
)

PLEDGE_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="legacy pledge",
    specs=_PLEDGE,
    creator=legacies.record_pledge,
    lister=legacies.list_pledges,
    getter=legacies.get_pledge,
    updater=legacies.update_pledge,
    statuses=legacies.PLEDGE_STATUSES,
    setter=legacies.set_pledge_status,
    list_fields=("id", "code", "donor_name", "estimated_cents", "received_cents", "status"),
    add_specs=(("pledged_on", "text", None),),
    add_required=("code", "donor_name"),
    extra=(
        plain_report_leaf(
            "by-status",
            "legacy pledges grouped by status",
            legacies.pledges_by_status,
            ("status", "pledges", "estimated_cents", "received_cents", "outstanding_cents"),
        ),
    ),
)


_RECEIPT: tuple[ArgSpec, ...] = (
    ("amount_cents", "text", None),
    ("estate_reference", "text", None),
    NOTES,
)

RECEIPT_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="legacy receipt",
    specs=_RECEIPT,
    creator=legacies.record_receipt,
    lister=legacies.list_receipts,
    getter=legacies.get_receipt,
    updater=legacies.update_receipt,
    statuses=legacies.RECEIPT_STATUSES,
    setter=legacies.set_receipt_status,
    list_fields=("id", "received_on", "amount_cents", "estate_reference", "status"),
    add_specs=(("received_on", "text", None),),
    add_required=("amount_cents", "received_on"),
    extra=(
        action_leaf(
            "reverse",
            "reverse a legacy receipt",
            legacies.reverse_receipt,
            (),
        ),
        plain_report_leaf(
            "by-year",
            "legacy receipts grouped by year",
            legacies.receipts_by_year,
            ("receipt_year", "receipts", "pledges", "amount_cents"),
        ),
    ),
)
