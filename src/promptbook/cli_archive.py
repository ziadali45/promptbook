"""CLI leaves for archive boxes and loans."""

from __future__ import annotations

from promptbook import archive
from promptbook.cli_register import child_leaves, stateful_leaves
from promptbook.cli_report_leaves import action_leaf, plain_report_leaf
from promptbook.cli_specs import CODE, NOTES, ArgSpec, Leaf

_BOX: tuple[ArgSpec, ...] = (
    CODE,
    ("label", "text", None),
    ("location", "text", None),
    ("item_count", "int", None),
    NOTES,
)

BOX_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="archive box",
    specs=_BOX,
    creator=archive.pack_box,
    lister=archive.list_boxes,
    getter=archive.get_box,
    updater=archive.update_box,
    statuses=archive.BOX_STATUSES,
    setter=archive.set_box_status,
    list_fields=("id", "code", "label", "location", "item_count", "status"),
    add_specs=(("production_id", "int", None), ("sealed_on", "text", None)),
    add_required=("code", "label"),
    extra=(
        plain_report_leaf(
            "by-location",
            "archive boxes grouped by location",
            archive.boxes_by_location,
            ("location", "boxes", "sealed_boxes", "items"),
        ),
    ),
)


_LOAN: tuple[ArgSpec, ...] = (
    ("borrower", "text", None),
    NOTES,
)

LOAN_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="archive loan",
    specs=_LOAN,
    creator=archive.loan_box,
    lister=archive.list_loans,
    getter=archive.get_loan,
    updater=archive.update_loan,
    statuses=archive.LOAN_STATUSES,
    setter=archive.set_loan_status,
    list_fields=("id", "borrower", "loaned_on", "due_on", "returned_on", "status"),
    add_specs=(("loaned_on", "text", None), ("due_on", "text", None)),
    add_required=("borrower", "loaned_on", "due_on"),
    extra=(
        action_leaf(
            "return",
            "return a loaned archive box",
            archive.return_loan,
            (("returned_on", "text", None),),
        ),
        plain_report_leaf(
            "by-borrower",
            "archive loans grouped by borrower",
            archive.loans_by_borrower,
            ("borrower", "loans", "open_loans", "lost_loans", "earliest_due_on"),
        ),
    ),
)
