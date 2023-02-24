"""CLI leaves for venues, bookings, and blackouts."""

from __future__ import annotations

from promptbook import venue_bookings, venues
from promptbook.cli_core import (
    ACTIVE,
    CODE,
    ID,
    NAME,
    NOTES,
    WINDOW_ARGS,
    ArgSpec,
    Leaf,
    active_leaf,
    actor_call,
    args_with,
    flag_value,
    id_paging,
    list_args,
    list_result,
    page_handler,
    record_handler,
    show_leaf,
    spec_values,
    update_leaf,
)
from promptbook.cli_core import require_conn as _conn

_VENUE: tuple[ArgSpec, ...] = (
    CODE,
    NAME,
    ("city", "text", None),
    ("address", "text", None),
    ("capacity", "int", None),
    ("stage_width_cm", "int", None),
    ("stage_depth_cm", "int", None),
    ("hire_cost_cents", "text", None),
    ("contact_name", "text", None),
    ("contact_email", "text", None),
    ("contact_phone", "text", None),
    ("access_notes", "text", None),
    NOTES,
)
