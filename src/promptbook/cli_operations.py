"""CLI leaves for workshops and enrolments.

Split from the company leaves module as the family count
grew past the size cap; auditions, payroll, vouchers,
insurance, and literary leaves stay in ``cli_company``.
"""

from __future__ import annotations

from promptbook import workshops
from promptbook.cli_register import child_leaves, stateful_leaves
from promptbook.cli_report_leaves import window_report_leaf
from promptbook.cli_specs import CODE, NAME, NOTES, ArgSpec, Leaf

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
