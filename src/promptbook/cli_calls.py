"""CLI leaves for rehearsal calls."""

from __future__ import annotations

from promptbook import rehearsal_calls
from promptbook.cli_register import child_leaves
from promptbook.cli_report_leaves import id_report_leaf
from promptbook.cli_specs import NOTES, ArgSpec, Leaf

_CALL: tuple[ArgSpec, ...] = (("absence_reason", "text", None), NOTES)

CALL_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="rehearsal call",
    specs=_CALL,
    creator=rehearsal_calls.create_call,
    lister=rehearsal_calls.list_calls,
    getter=rehearsal_calls.get_call,
    updater=rehearsal_calls.update_call,
    statuses=rehearsal_calls.STATUSES,
    setter=rehearsal_calls.set_call_status,
    list_fields=("id", "person_id", "role_id", "call_time", "status", "arrived_at"),
    add_specs=(
        ("person_id", "int", None),
        ("role_id", "int", None),
        ("call_time", "text", None),
    ),
    add_required=("person_id",),
    status_specs=(("arrived_at", "text", None), ("absence_reason", "text", None)),
    parent_field="rehearsal_id",
)

CALL_REPORT_LEAVES: tuple[Leaf, ...] = (
    id_report_leaf(
        "sheet",
        "call sheet for a rehearsal",
        rehearsal_calls.call_sheet,
        ("call_id", "person_code", "person_name", "role_name", "call_time", "status"),
    ),
    id_report_leaf(
        "person",
        "calls held by a person",
        rehearsal_calls.person_calls,
        ("call_id", "production_code", "rehearsal_on", "starts_at", "status"),
    ),
    id_report_leaf(
        "attendance",
        "attendance summary",
        rehearsal_calls.attendance_summary,
        ("status", "calls", "people"),
    ),
    id_report_leaf(
        "hours",
        "attended minutes per person",
        rehearsal_calls.rehearsal_hours,
        ("person_code", "person_name", "attended_calls", "minutes"),
    ),
)
