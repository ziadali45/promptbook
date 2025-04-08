"""CLI leaves for legacy pledges and receipts."""

from __future__ import annotations

from promptbook import legacies
from promptbook.cli_register import stateful_leaves
from promptbook.cli_report_leaves import plain_report_leaf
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
