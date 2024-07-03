"""CLI leaves for workshops, enrolments, and literary work.

Split from the company leaves module as the family count
grew past the size cap; auditions, payroll, vouchers, and
insurance leaves stay in ``cli_company``.
"""

from __future__ import annotations

from promptbook import keys, literary, sponsors, storage, workshops
from promptbook.cli_core import actor_call, record_handler
from promptbook.cli_register import child_leaves, register_family_leaves, stateful_leaves
from promptbook.cli_report_leaves import (
    as_of_report_leaf,
    plain_report_leaf,
    window_report_leaf,
)
from promptbook.cli_specs import CODE, ID, NAME, NOTES, ArgSpec, Leaf, args_with

_WORKSHOP: tuple[ArgSpec, ...] = (
    CODE,
    ("title", "text", None),
    ("facilitator", "text", None),
    ("capacity", "int", None),
    ("fee_cents", "text", None),
    NOTES,
)

WORKSHOP_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="workshop",
    specs=_WORKSHOP,
    creator=workshops.create_workshop,
    lister=workshops.list_workshops,
    getter=workshops.get_workshop,
    updater=workshops.update_workshop,
    statuses=workshops.WORKSHOP_STATUSES,
    setter=workshops.set_workshop_status,
    list_fields=("id", "code", "title", "session_on", "capacity", "status"),
    add_specs=(
        ("session_on", "text", None),
        ("starts_at", "text", None),
        ("ends_at", "text", None),
        ("production_id", "int", None),
    ),
    add_required=("code", "title", "session_on", "starts_at", "ends_at"),
    extra=(
        window_report_leaf(
            "summary",
            "workshop places and income",
            workshops.workshop_summary,
            ("workshop_id", "code", "session_on", "booked_places", "paid_cents"),
        ),
        window_report_leaf(
            "facilitators",
            "facilitator session load",
            workshops.facilitator_load,
            ("facilitator", "sessions", "booked_places", "paid_cents"),
        ),
    ),
)


_ENROLMENT: tuple[ArgSpec, ...] = (
    NAME,
    ("email", "text", None),
    ("places", "int", None),
    ("paid_cents", "text", None),
    NOTES,
)

ENROLMENT_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="workshop enrolment",
    specs=_ENROLMENT,
    creator=workshops.enrol,
    lister=workshops.list_enrolments,
    getter=workshops.get_enrolment,
    updater=workshops.update_enrolment,
    statuses=workshops.ENROLMENT_STATUSES,
    setter=workshops.set_enrolment_status,
    list_fields=("id", "name", "places", "paid_cents", "status"),
    add_required=("name",),
)
_SUBMISSION: tuple[ArgSpec, ...] = (
    CODE,
    ("title", "text", None),
    ("writer", "text", None),
    ("cast_size", "int", None),
    ("running_minutes", "int", None),
    NOTES,
)

SUBMISSION_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="script submission",
    specs=_SUBMISSION,
    creator=literary.log_submission,
    lister=literary.list_submissions,
    getter=literary.get_submission,
    updater=literary.update_submission,
    statuses=literary.SUBMISSION_STATUSES,
    setter=literary.set_submission_status,
    list_fields=("id", "code", "title", "writer", "submitted_on", "status"),
    add_specs=(("submitted_on", "text", None),),
    add_required=("code", "title", "writer", "submitted_on"),
    extra=(
        plain_report_leaf(
            "board",
            "submissions ranked by reader score",
            literary.submission_board,
            ("submission_id", "code", "title", "status", "reports", "mean_score"),
        ),
        as_of_report_leaf(
            "stale",
            "long-waiting submissions",
            lambda conn, as_of: literary.stale_submissions(conn, as_of=as_of),
            ("submission_id", "code", "title", "submitted_on", "status"),
        ),
    ),
)

_REPORT: tuple[ArgSpec, ...] = (
    ("reader", "text", None),
    ("score", "int", None),
    ("recommendation", "choice", literary.RECOMMENDATIONS),
    ("summary", "text", None),
    NOTES,
)

READER_REPORT_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="reader report",
    specs=_REPORT,
    creator=literary.add_report,
    lister=literary.list_reports,
    getter=literary.get_report,
    updater=literary.update_report,
    list_fields=("id", "reader", "reported_on", "score", "recommendation"),
    add_specs=(("reported_on", "text", None),),
    add_required=("reader", "reported_on"),
)


_UNIT: tuple[ArgSpec, ...] = (
    CODE,
    NAME,
    ("location", "text", None),
    ("capacity_items", "int", None),
    ("monthly_cost_cents", "text", None),
    NOTES,
)

UNIT_LEAVES: tuple[Leaf, ...] = register_family_leaves(
    entity="storage unit",
    specs=_UNIT,
    creator=storage.create_unit,
    lister=storage.list_units,
    getter=storage.get_unit,
    updater=storage.update_unit,
    set_active=storage.set_unit_active,
    list_fields=("id", "code", "name", "location", "capacity_items", "active"),
    add_required=("code", "name"),
    extra=(
        plain_report_leaf(
            "summary",
            "storage unit summary",
            storage.unit_summary,
            ("unit_id", "code", "capacity_items", "held_items", "monthly_cost_cents"),
        ),
    ),
)

_ITEM: tuple[ArgSpec, ...] = (
    ("label", "text", None),
    ("quantity", "int", None),
    NOTES,
)

STORED_ITEM_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="stored item",
    specs=_ITEM,
    creator=storage.store_item,
    lister=storage.list_items,
    getter=storage.get_item,
    updater=storage.update_item,
    statuses=storage.ITEM_STATUSES,
    setter=storage.set_item_status,
    list_fields=("id", "label", "quantity", "stored_on", "status"),
    add_specs=(("stored_on", "text", None), ("production_id", "int", None)),
    add_required=("label", "stored_on"),
    status_specs=(("removed_on", "text", None),),
)


_KEY: tuple[ArgSpec, ...] = (
    CODE,
    ("label", "text", None),
    ("venue", "text", None),
    ("copies", "int", None),
    NOTES,
)

KEY_LEAVES: tuple[Leaf, ...] = register_family_leaves(
    entity="access key",
    specs=_KEY,
    creator=keys.create_key,
    lister=keys.list_keys,
    getter=keys.get_key,
    updater=keys.update_key,
    set_active=keys.set_key_active,
    list_fields=("id", "code", "label", "venue", "copies", "active"),
    add_required=("code", "label"),
    extra=(
        plain_report_leaf(
            "out",
            "copies out per key",
            keys.keys_out,
            ("key_id", "code", "copies", "copies_out", "copies_lost"),
        ),
        as_of_report_leaf(
            "overdue",
            "overdue key loans",
            keys.overdue_loans,
            ("loan_id", "key_code", "holder", "due_on", "days_overdue"),
        ),
    ),
)

_LOAN: tuple[ArgSpec, ...] = (("holder", "text", None), NOTES)

LOAN_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="key loan",
    specs=_LOAN,
    creator=keys.issue_key,
    lister=keys.list_loans,
    getter=keys.get_loan,
    updater=keys.update_loan,
    statuses=keys.LOAN_STATUSES,
    setter=keys.set_loan_status,
    list_fields=("id", "holder", "issued_on", "due_on", "returned_on", "status"),
    add_specs=(
        ("issued_on", "text", None),
        ("due_on", "text", None),
        ("person_id", "int", None),
    ),
    add_required=("holder", "issued_on"),
    status_specs=(("returned_on", "text", None),),
)


_SPONSOR: tuple[ArgSpec, ...] = (
    CODE,
    NAME,
    ("contact", "text", None),
    ("tier", "choice", sponsors.TIERS),
    ("pledged_cents", "text", None),
    NOTES,
)

SPONSOR_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="sponsor",
    specs=_SPONSOR,
    creator=sponsors.create_sponsor,
    lister=sponsors.list_sponsors,
    getter=sponsors.get_sponsor,
    updater=sponsors.update_sponsor,
    statuses=sponsors.SPONSOR_STATUSES,
    setter=sponsors.set_sponsor_status,
    list_fields=("id", "code", "name", "tier", "pledged_cents", "received_cents", "status"),
    add_specs=(("starts_on", "text", None), ("ends_on", "text", None)),
    add_required=("code", "name"),
    extra=(
        (
            "receive",
            "record sponsorship received",
            record_handler(
                lambda a, c: actor_call(
                    sponsors.receive_sponsorship, c, a.id, amount_cents=a.amount_cents
                )
            ),
            args_with((("amount_cents", "int", None),), ID, required=("id", "amount_cents")),
        ),
        plain_report_leaf(
            "tiers",
            "pledges by sponsor tier",
            sponsors.tier_summary,
            ("tier", "sponsors", "pledged_cents", "received_cents", "outstanding_cents"),
        ),
        as_of_report_leaf(
            "benefits-due",
            "promised benefits due",
            sponsors.benefits_due,
            ("benefit_id", "sponsor_name", "benefit", "due_on"),
        ),
    ),
)

_BENEFIT: tuple[ArgSpec, ...] = (("benefit", "text", None), NOTES)

BENEFIT_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="sponsor benefit",
    specs=_BENEFIT,
    creator=sponsors.promise_benefit,
    lister=sponsors.list_benefits,
    getter=sponsors.get_benefit,
    updater=sponsors.update_benefit,
    statuses=sponsors.BENEFIT_STATUSES,
    setter=sponsors.set_benefit_status,
    list_fields=("id", "benefit", "due_on", "delivered_on", "status"),
    add_specs=(("due_on", "text", None), ("production_id", "int", None)),
    add_required=("benefit",),
    status_specs=(("delivered_on", "text", None),),
)
