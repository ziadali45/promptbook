"""CLI leaves for privacy requests and handling steps."""

from __future__ import annotations

from promptbook import privacy
from promptbook.cli_register import child_leaves, stateful_leaves
from promptbook.cli_report_leaves import as_of_report_leaf, plain_report_leaf
from promptbook.cli_specs import CODE, NOTES, ArgSpec, Leaf

_REQUEST: tuple[ArgSpec, ...] = (
    CODE,
    ("subject_name", "text", None),
    ("kind", "choice", privacy.REQUEST_KINDS),
    ("owner", "text", None),
    ("identity_verified", "flag", None),
    ("outcome_reason", "text", None),
    NOTES,
)

REQUEST_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="privacy request",
    specs=_REQUEST,
    creator=privacy.log_request,
    lister=privacy.list_requests,
    getter=privacy.get_request,
    updater=privacy.update_request,
    statuses=privacy.REQUEST_STATUSES,
    setter=privacy.set_request_status,
    list_fields=("id", "code", "subject_name", "kind", "due_on", "status"),
    add_specs=(("received_on", "text", None), ("due_on", "text", None)),
    add_required=("code", "subject_name", "kind", "received_on"),
    status_specs=(
        ("identity_verified", "flag", None),
        ("completed_on", "text", None),
        ("outcome_reason", "text", None),
    ),
    extra=(
        as_of_report_leaf(
            "overdue",
            "privacy requests past due",
            privacy.overdue_requests,
            ("request_id", "code", "subject_name", "kind", "due_on", "days_overdue"),
        ),
        plain_report_leaf(
            "workload",
            "privacy requests by owner and kind",
            privacy.request_workload,
            ("owner", "kind", "requests", "open_requests", "unverified_open"),
        ),
    ),
)

_STEP: tuple[ArgSpec, ...] = (
    ("label", "text", None),
    ("owner", "text", None),
    NOTES,
)

STEP_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="privacy request step",
    specs=_STEP,
    creator=privacy.add_step,
    lister=privacy.list_steps,
    getter=privacy.get_step,
    updater=privacy.update_step,
    statuses=privacy.STEP_STATUSES,
    setter=privacy.set_step_status,
    list_fields=("id", "label", "owner", "due_on", "completed_on", "status"),
    add_specs=(("due_on", "text", None),),
    add_required=("label",),
    status_specs=(("completed_on", "text", None),),
    extra=(
        as_of_report_leaf(
            "due",
            "privacy steps due by a date",
            privacy.steps_due,
            ("step_id", "request_code", "label", "owner", "due_on", "days_overdue"),
        ),
    ),
)
