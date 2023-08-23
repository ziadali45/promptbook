"""CLI leaves for audience families."""

from __future__ import annotations

from promptbook import audience
from promptbook.cli_core import actor_call, list_result, page_handler, record_handler
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import child_leaves, register_leaves
from promptbook.cli_specs import (
    CODE,
    NAME,
    NOTES,
    ArgSpec,
    Leaf,
    active_choice_args,
    args_with,
    flag_value,
    spec_values,
)

_PATRON: tuple[ArgSpec, ...] = (
    CODE,
    NAME,
    ("email", "text", None),
    ("phone", "text", None),
    ("kind", "choice", audience.PATRON_KINDS),
    ("consent_email", "flag", None),
    ("consent_post", "flag", None),
    NOTES,
)
