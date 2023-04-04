"""Generic register leaves for CLI families.

Every register family exposes the same five leaves —
add, list, show, update, set-active — with family-specific
add/list handlers. Building them here once keeps the
per-family CLI modules to their specs and extra leaves.
"""

from __future__ import annotations

from typing import Any

from promptbook.cli_core import active_leaf, show_leaf, update_leaf
from promptbook.cli_specs import ArgSpec, Configure, Handler, Leaf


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
