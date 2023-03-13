"""CLI leaves for props, costumes, and fittings."""

from __future__ import annotations

from promptbook import costumes, props
from promptbook.cli_core import (
    ACTIVE,
    CODE,
    ID,
    NAME,
    NOTES,
    active_leaf,
    actor_call,
    list_result,
    page_handler,
    record_handler,
    show_leaf,
    update_leaf,
)
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_specs import (
    ArgSpec,
    Leaf,
    args_with,
    flag_value,
    id_paging,
    list_args,
    spec_values,
)
from promptbook.inventory import ASSIGNMENT_STATUSES, CONDITIONS

_PROP: tuple[ArgSpec, ...] = (
    CODE,
    NAME,
    ("category", "choice", props.CATEGORIES),
    ("quantity", "int", None),
    ("condition", "choice", CONDITIONS),
    ("location", "text", None),
    ("owner", "text", None),
    ("replacement_cost_cents", "text", None),
    NOTES,
)
