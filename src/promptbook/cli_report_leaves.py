"""Report and status leaves for CLI families.

Split from the register-leaf builders: these leaves only
read (or flip one status), while ``cli_register`` builds
the add/list/show/update families. Keeping the read-side
shapes here lets each module stay under the size cap.
"""

from __future__ import annotations

from typing import Any

from promptbook.cli_core import actor_call, list_result, record_handler, require_conn
from promptbook.cli_specs import ID, WINDOW_ARGS, ArgSpec, Leaf, args_with, spec_values


def id_report_leaf(name: str, help_text: str, fn: Any, fields: tuple[str, ...]) -> Leaf:
    """Report leaf taking ``--id`` and printing rows as a list."""

    return (
        name,
        help_text,
        lambda a, c: list_result(fn(require_conn(c), a.id), fields),
        args_with((ID,), required=("id",)),
    )


def window_report_leaf(name: str, help_text: str, fn: Any, fields: tuple[str, ...]) -> Leaf:
    """Report leaf taking ``--since``/``--until``."""

    return (
        name,
        help_text,
        lambda a, c: list_result(fn(require_conn(c), since=a.since, until=a.until), fields),
        WINDOW_ARGS,
    )


def as_of_report_leaf(name: str, help_text: str, fn: Any, fields: tuple[str, ...]) -> Leaf:
    """Report leaf taking ``--as-of``."""
    return (
        name,
        help_text,
        lambda a, c: list_result(fn(require_conn(c), as_of=a.as_of), fields),
        args_with((("as_of", "text", None),), required=("as_of",)),
    )


def plain_report_leaf(name: str, help_text: str, fn: Any, fields: tuple[str, ...]) -> Leaf:
    """Report leaf with no arguments."""

    return (
        name,
        help_text,
        lambda a, c: list_result(fn(require_conn(c)), fields),
        args_with(()),
    )


def status_leaf(
    entity: str,
    setter: Any,
    statuses: tuple[str, ...],
    name: str = "status",
    specs: tuple[ArgSpec, ...] = (),
) -> Leaf:
    """Status leaf taking ``--id``, ``--status``, and extras."""
    return (
        name,
        f"set {entity} status",
        record_handler(
            lambda a, c: actor_call(setter, c, a.id, status=a.status, **spec_values(a, specs))
        ),
        args_with(
            (("status", "choice", statuses), *specs),
            ID,
            required=("id", "status"),
        ),
    )
