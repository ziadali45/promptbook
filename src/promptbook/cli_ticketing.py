"""CLI leaves for performances and ticketing."""

from __future__ import annotations

from promptbook import performances, ticketing
from promptbook.cli_core import (
    NOTES,
    actor_call,
    list_result,
    page_handler,
    record_handler,
    show_leaf,
)
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_specs import (
    ID,
    WINDOW_ARGS,
    ArgSpec,
    Leaf,
    args_with,
    id_paging,
)

_PERFORMANCE: tuple[ArgSpec, ...] = (
    ("venue_id", "int", None),
    ("performance_on", "text", None),
    ("starts_at", "text", None),
    ("doors_at", "text", None),
    ("running_minutes", "int", None),
    ("interval_minutes", "int", None),
    ("capacity", "int", None),
    NOTES,
)

PERFORMANCE_LEAVES: tuple[Leaf, ...] = (
    (
        "schedule",
        "schedule a performance",
        record_handler(
            lambda a, c: actor_call(
                performances.schedule_performance,
                c,
                a.id,
                a.venue_id,
                performance_on=a.performance_on,
                starts_at=a.starts_at,
                doors_at=a.doors_at,
                running_minutes=a.running_minutes,
                interval_minutes=a.interval_minutes,
                capacity=a.capacity,
                notes=a.notes,
            )
        ),
        args_with(
            _PERFORMANCE,
            ID,
            required=("id", "venue_id", "performance_on", "starts_at"),
        ),
    ),
)
