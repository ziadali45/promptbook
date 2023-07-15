"""CLI leaves for rehearsal calls."""

from __future__ import annotations

from promptbook import rehearsal_calls
from promptbook.cli_core import actor_call, page_handler, record_handler, show_leaf, update_leaf
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import id_report_leaf
from promptbook.cli_specs import NOTES, ArgSpec, Leaf, args_with, id_choice_args, spec_values

_CALL: tuple[ArgSpec, ...] = (("absence_reason", "text", None), NOTES)

CALL_LEAVES: tuple[Leaf, ...] = (
    (
        "add",
        "call a person to a rehearsal",
        record_handler(
            lambda a, c: actor_call(
                rehearsal_calls.create_call,
                c,
                a.rehearsal_id,
                a.person_id,
                role_id=a.role_id,
                call_time=a.call_time,
                **spec_values(a, _CALL),
            )
        ),
        args_with(
            _CALL,
            ("rehearsal_id", "int", None),
            ("person_id", "int", None),
            ("role_id", "int", None),
            ("call_time", "text", None),
            required=("rehearsal_id", "person_id"),
        ),
    ),
    (
        "list",
        "list calls for a rehearsal",
        page_handler(
            lambda a, c, limit, offset: rehearsal_calls.list_calls(
                _conn(c), a.id, status=a.status, limit=limit, offset=offset
            ),
            ("id", "person_id", "role_id", "call_time", "status", "arrived_at"),
        ),
        id_choice_args("status", rehearsal_calls.STATUSES),
    ),
    show_leaf("show", "rehearsal call", rehearsal_calls.get_call),
    (
        "status",
        "mark rehearsal call attendance",
        record_handler(
            lambda a, c: actor_call(
                rehearsal_calls.set_call_status,
                c,
                a.id,
                status=a.status,
                arrived_at=a.arrived_at,
                absence_reason=a.absence_reason,
            )
        ),
        args_with(
            (
                ("status", "choice", rehearsal_calls.STATUSES),
                ("arrived_at", "text", None),
                ("absence_reason", "text", None),
            ),
            ("id", "int", None),
            required=("id", "status"),
        ),
    ),
)

CALL_REPORT_LEAVES: tuple[Leaf, ...] = (
    update_leaf("update", "a rehearsal call", _CALL, rehearsal_calls.update_call),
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
