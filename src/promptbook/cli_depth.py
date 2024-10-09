"""CLI leaves for depth families: commissions first."""

from __future__ import annotations

from promptbook import commissions, young_performers
from promptbook.cli_register import child_leaves, stateful_leaves
from promptbook.cli_report_leaves import (
    action_leaf,
    as_of_report_leaf,
    plain_report_leaf,
    window_report_leaf,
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

_INSTALMENT: tuple[ArgSpec, ...] = (
    ("label", "text", None),
    ("amount_cents", "text", None),
    NOTES,
)

INSTALMENT_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="commission instalment",
    specs=_INSTALMENT,
    creator=commissions.schedule_instalment,
    lister=commissions.list_instalments,
    getter=commissions.get_instalment,
    updater=commissions.update_instalment,
    statuses=commissions.INSTALMENT_STATUSES,
    setter=commissions.set_instalment_status,
    list_fields=("id", "label", "due_on", "amount_cents", "paid_on", "status"),
    add_specs=(("due_on", "text", None),),
    add_required=("label",),
    extra=(
        action_leaf(
            "pay",
            "pay a commission instalment",
            commissions.pay_instalment,
            (("paid_on", "text", None),),
        ),
        as_of_report_leaf(
            "due",
            "unpaid instalments due",
            commissions.instalments_due,
            ("instalment_id", "commission_code", "label", "due_on", "days_overdue"),
        ),
    ),
)

_LICENCE: tuple[ArgSpec, ...] = (
    CODE,
    ("guardian", "text", None),
    ("max_hours_week", "int", None),
    NOTES,
)

LICENCE_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="young performer licence",
    specs=_LICENCE,
    creator=young_performers.apply_licence,
    lister=young_performers.list_licences,
    getter=young_performers.get_licence,
    updater=young_performers.update_licence,
    statuses=young_performers.LICENCE_STATUSES,
    setter=young_performers.set_licence_status,
    list_fields=("id", "code", "person_id", "expires_on", "max_hours_week", "status"),
    add_specs=(
        ("person_id", "int", None),
        ("production_id", "int", None),
        ("issued_on", "text", None),
        ("expires_on", "text", None),
    ),
    add_required=("code", "person_id"),
    extra=(
        as_of_report_leaf(
            "expiring",
            "granted licences expiring soon",
            young_performers.licences_expiring,
            ("licence_id", "code", "performer", "expires_on", "days_left"),
        ),
        window_report_leaf(
            "hours",
            "rostered minutes per licence",
            young_performers.licence_hours,
            ("licence_id", "code", "performer", "shifts", "minutes"),
        ),
    ),
)

_SHIFT: tuple[ArgSpec, ...] = (("venue", "text", None), NOTES)

CHAPERONE_SHIFT_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="chaperone shift",
    specs=_SHIFT,
    creator=young_performers.roster_shift,
    lister=young_performers.list_shifts,
    getter=young_performers.get_shift,
    updater=young_performers.update_shift,
    statuses=young_performers.SHIFT_STATUSES,
    setter=young_performers.set_shift_status,
    list_fields=("id", "shift_on", "starts_at", "ends_at", "venue", "status"),
    add_specs=(
        ("shift_on", "text", None),
        ("starts_at", "text", None),
        ("ends_at", "text", None),
        ("chaperone_id", "int", None),
    ),
    add_required=("shift_on", "starts_at", "ends_at"),
    extra=(
        as_of_report_leaf(
            "unchaperoned",
            "future shifts with no chaperone",
            young_performers.unchaperoned_shifts,
            ("shift_id", "licence_code", "performer", "shift_on", "starts_at"),
        ),
    ),
)
