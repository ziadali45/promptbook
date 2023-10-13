"""Generic register leaves for CLI families.

Every register family exposes the same five leaves —
add, list, show, update, set-active — with family-specific
add/list handlers. Building them here once keeps the
per-family CLI modules to their specs and extra leaves.
"""

from __future__ import annotations

from typing import Any

from promptbook.cli_core import (
    active_leaf,
    actor_call,
    list_result,
    page_handler,
    record_handler,
    require_conn,
    show_leaf,
    update_leaf,
)
from promptbook.cli_specs import (
    ACTIVE,
    ID,
    WINDOW_ARGS,
    ArgSpec,
    Configure,
    Handler,
    Leaf,
    active_choice_args,
    args_with,
    flag_value,
    id_choice_args,
    id_paging,
    list_args,
    spec_values,
)


def register_leaves(
    *,
    entity: str,
    specs: tuple[ArgSpec, ...],
    add_handler: Handler,
    add_configure: Configure,
    list_handler: Handler,
    list_configure: Configure,
    getter: Any,
    updater: Any,
    set_active: Any,
    list_label: str | None = None,
    extra: tuple[Leaf, ...] = (),
) -> tuple[Leaf, ...]:
    article = "an" if entity[0] in "aeiou" else "a"
    return (
        ("add", f"add {article} {entity}", add_handler, add_configure),
        ("list", list_label or f"list {entity}s", list_handler, list_configure),
        show_leaf("show", entity, getter),
        update_leaf("update", f"{article} {entity}", specs, updater),
        active_leaf("set-active", f"{article} {entity}", set_active),
        *extra,
    )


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
            lambda a, c: actor_call(
                setter, c, a.id, status=a.status, **spec_values(a, specs)
            )
        ),
        args_with(
            (("status", "choice", statuses), *specs),
            ID,
            required=("id", "status"),
        ),
    )


def child_leaves(
    *,
    entity: str,
    specs: tuple[ArgSpec, ...],
    creator: Any,
    lister: Any,
    getter: Any,
    updater: Any,
    statuses: tuple[str, ...],
    setter: Any,
    list_fields: tuple[str, ...],
    add_specs: tuple[ArgSpec, ...] = (),
    add_required: tuple[str, ...] = (),
    status_specs: tuple[ArgSpec, ...] = (),
    extra: tuple[Leaf, ...] = (),
    add_name: str = "add",
    parent_field: str = "id",
    list_name: str = "list",
    show_name: str = "show",
    update_name: str = "update",
    status_name: str = "status",
) -> tuple[Leaf, ...]:
    """Add/list/show/update/status leaves for a child family.

    ``add_specs`` carry create-only values (dates, refs);
    ``status_specs`` ride along with a status change.
    """
    all_specs = (*specs, *add_specs)
    parent_spec: ArgSpec = ID if parent_field == "id" else (parent_field, "int", None)
    add = (
        add_name,
        f"add a {entity}",
        record_handler(
            lambda a, c: actor_call(
                creator, c, getattr(a, parent_field), **spec_values(a, all_specs)
            )
        ),
        args_with(all_specs, parent_spec, required=(parent_field, *add_required)),
    )
    if statuses:
        listing = (
            list_name,
            f"list {entity} records",
            page_handler(
                lambda a, c, limit, offset: lister(
                    require_conn(c), a.id, status=a.status, limit=limit, offset=offset
                ),
                list_fields,
            ),
            id_choice_args("status", statuses),
        )
    else:
        listing = (
            list_name,
            f"list {entity} records",
            page_handler(
                lambda a, c, limit, offset: lister(
                    require_conn(c), a.id, limit=limit, offset=offset
                ),
                list_fields,
            ),
            id_paging,
        )
    leaves: tuple[Leaf, ...] = (
        add,
        listing,
        show_leaf(show_name, entity, getter),
        update_leaf(update_name, f"a {entity}", specs, updater),
    )
    if setter is not None:
        leaves += (
            (
                status_name,
                f"set {entity} status",
                record_handler(
                    lambda a, c: actor_call(
                        setter, c, a.id, status=a.status, **spec_values(a, status_specs)
                    )
                ),
                args_with(
                    (("status", "choice", statuses), *status_specs),
                    ID,
                    required=("id", "status"),
                ),
            ),
        )
    return (*leaves, *extra)


def stateful_leaves(
    *,
    entity: str,
    specs: tuple[ArgSpec, ...],
    creator: Any,
    lister: Any,
    getter: Any,
    updater: Any,
    statuses: tuple[str, ...],
    setter: Any,
    list_fields: tuple[str, ...],
    add_specs: tuple[ArgSpec, ...] = (),
    add_required: tuple[str, ...] = (),
    status_specs: tuple[ArgSpec, ...] = (),
    extra: tuple[Leaf, ...] = (),
) -> tuple[Leaf, ...]:
    """Add/list/show/update/status leaves for a stateful family.

    The creator receives every spec value by name, so
    create-only dates and references ride in ``add_specs``
    beside the updatable fields in ``specs``. The lister is
    the status-filtered page function every such family has.
    """
    all_specs = (*specs, *add_specs)
    return (
        (
            "add",
            f"add a {entity}",
            record_handler(lambda a, c: actor_call(creator, c, **spec_values(a, all_specs))),
            args_with(all_specs, required=add_required),
        ),
        (
            "list",
            f"list {entity} records",
            page_handler(
                lambda a, c, limit, offset: lister(
                    require_conn(c), status=a.status, limit=limit, offset=offset
                ),
                list_fields,
            ),
            list_args((("status", "choice", statuses),)),
        ),
        show_leaf("show", entity, getter),
        update_leaf("update", f"a {entity}", specs, updater),
        status_leaf(entity, setter, statuses, specs=status_specs),
        *extra,
    )


def register_family_leaves(
    *,
    entity: str,
    specs: tuple[ArgSpec, ...],
    creator: Any,
    lister: Any,
    getter: Any,
    updater: Any,
    set_active: Any,
    list_fields: tuple[str, ...],
    add_required: tuple[str, ...] = (),
    add_specs: tuple[ArgSpec, ...] = (),
    choice_field: str | None = None,
    choice_values: tuple[str, ...] = (),
    extra: tuple[Leaf, ...] = (),
) -> tuple[Leaf, ...]:
    """Register leaves for a family with the standard handlers.

    The creator takes every spec value by name; the lister
    takes ``active`` plus the optional choice filter. This
    is the shape every register family already had, written
    once instead of as two lambdas per family.
    """

    def list_handler(args: Any, conn: Any, limit: int, offset: int) -> Any:
        filters = {choice_field: getattr(args, choice_field)} if choice_field else {}
        return lister(
            require_conn(conn),
            active=flag_value(args.active),
            limit=limit,
            offset=offset,
            **filters,
        )

    return register_leaves(
        entity=entity,
        specs=specs,
        add_handler=record_handler(
            lambda a, c: actor_call(creator, c, **spec_values(a, (*specs, *add_specs)))
        ),
        add_configure=args_with((*specs, *add_specs), required=add_required),
        list_handler=page_handler(list_handler, list_fields),
        list_configure=(
            active_choice_args(choice_field, choice_values)
            if choice_field
            else list_args((ACTIVE,))
        ),
        getter=getter,
        updater=updater,
        set_active=set_active,
        extra=extra,
    )
