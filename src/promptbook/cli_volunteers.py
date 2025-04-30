"""CLI leaves for volunteers and shifts."""

from __future__ import annotations

from promptbook import volunteers
from promptbook.cli_register import child_leaves, stateful_leaves
from promptbook.cli_report_leaves import plain_report_leaf
from promptbook.cli_specs import CODE, NOTES, ArgSpec, Leaf

_VOLUNTEER: tuple[ArgSpec, ...] = (
    CODE,
    ("name", "text", None),
    ("email", "text", None),
    ("skills", "text", None),
    NOTES,
)

VOLUNTEER_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="volunteer",
    specs=_VOLUNTEER,
    creator=volunteers.register_volunteer,
    lister=volunteers.list_volunteers,
    getter=volunteers.get_volunteer,
    updater=volunteers.update_volunteer,
    statuses=volunteers.VOLUNTEER_STATUSES,
    setter=volunteers.set_volunteer_status,
    list_fields=("id", "code", "name", "email", "joined_on", "status"),
    add_specs=(("joined_on", "text", None),),
    add_required=("code", "name"),
    extra=(
        plain_report_leaf(
            "by-status",
            "volunteers grouped by status",
            volunteers.volunteers_by_status,
            ("status", "volunteers", "earliest_joined_on"),
        ),
    ),
)


_SHIFT: tuple[ArgSpec, ...] = (
    ("role", "text", None),
    ("minutes", "int", None),
    NOTES,
)

SHIFT_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="volunteer shift",
    specs=_SHIFT,
    creator=volunteers.schedule_shift,
    lister=volunteers.list_shifts,
    getter=volunteers.get_shift,
    updater=volunteers.update_shift,
    statuses=volunteers.SHIFT_STATUSES,
    setter=volunteers.set_shift_status,
    list_fields=("id", "shift_on", "role", "minutes", "status"),
    add_specs=(("production_id", "int", None), ("shift_on", "text", None)),
    add_required=("shift_on",),
    extra=(
        plain_report_leaf(
            "by-role",
            "worked volunteer minutes by role",
            volunteers.shift_minutes_by_role,
            ("role", "worked_shifts", "volunteers", "worked_minutes"),
        ),
    ),
)
