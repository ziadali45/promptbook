"""Declarative CLI core: leaf tables, handlers, JSON output.

Exit codes: 0 answered, 1 negative/partial (conflict, not
found), 2 unusable input (validation). Records print as JSON
objects; pages and reports print as ``{total, items}``.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable
from dataclasses import asdict, is_dataclass
from typing import Any

from promptbook.errors import ConflictError, NotFoundError, PromptbookError, ValidationError
from promptbook.observability import record_command
from promptbook.store import Conn

Configure = Callable[[argparse.ArgumentParser], None]
Handler = Callable[[argparse.Namespace, Conn | None], Any]
Leaf = tuple[str, str, Handler, Configure]
ArgSpec = tuple[str, str, Any]

CODE: ArgSpec = ("code", "text", None)
NAME: ArgSpec = ("name", "text", None)
NOTES: ArgSpec = ("notes", "text", None)
ACTIVE: ArgSpec = ("active", "flag", None)
ID: ArgSpec = ("id", "int", None)
ON: ArgSpec = ("on", "text", None)
WINDOW: tuple[ArgSpec, ...] = (("since", "text", None), ("until", "text", None))


def _add_spec(parser: argparse.ArgumentParser, spec: ArgSpec, required: bool) -> None:
    name, kind, rule = spec
    flag = "--" + name.replace("_", "-")
    if kind == "int":
        parser.add_argument(flag, type=int, required=required)
    elif kind == "choice":
        parser.add_argument(flag, choices=rule, required=required)
    elif kind == "flag":
        parser.add_argument(flag, choices=("yes", "no"), required=required)
    else:
        parser.add_argument(flag, required=required)


def args_with(
    specs: tuple[ArgSpec, ...], *extra: ArgSpec, required: tuple[str, ...] = ()
) -> Configure:
    def configure(parser: argparse.ArgumentParser) -> None:
        for spec in (*specs, *extra):
            _add_spec(parser, spec, spec[0] in required)

    return configure


def id_paging(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--id", type=int, required=True)
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--offset", type=int, default=0)


def list_args(specs: tuple[ArgSpec, ...]) -> Configure:
    def configure(parser: argparse.ArgumentParser) -> None:
        for spec in specs:
            _add_spec(parser, spec, required=False)
        parser.add_argument("--limit", type=int, default=50)
        parser.add_argument("--offset", type=int, default=0)

    return configure


WINDOW_ARGS: Configure = args_with(WINDOW, required=("since", "until"))
ON_ARGS: Configure = args_with((ON,), required=("on",))
ID_ARGS: Configure = args_with((ID,), required=("id",))
ACTIVE_ARGS: Configure = args_with((ACTIVE, ID), required=("id", "active"))


def flag_value(value: str | None) -> bool | None:
    if value is None:
        return None
    return value == "yes"


def spec_values(args: argparse.Namespace, specs: tuple[ArgSpec, ...]) -> dict[str, Any]:
    values: dict[str, Any] = {}
    for name, kind, _rule in specs:
        value = getattr(args, name, None)
        if kind == "flag" and value is not None:
            value = value == "yes"
        values[name] = value
    return values


def require_conn(conn: Conn | None) -> Conn:
    if conn is None:
        raise PromptbookError("database_required", "a database is required")
    return conn


def actor_call(fn: Callable[..., Any], conn: Conn | None, *args: Any, **values: Any) -> Any:
    return fn(require_conn(conn), *args, actor="cli", **values)


def record_handler(fn: Handler) -> Handler:
    return fn


def page_handler(fn: Callable[..., Any], fields: tuple[str, ...]) -> Handler:
    def handle(args: argparse.Namespace, conn: Conn | None) -> dict[str, Any]:
        page = fn(args, conn, args.limit, args.offset)
        return {
            "total": page.total,
            "items": [{field: getattr(item, field) for field in fields} for item in page.items],
        }

    return handle


def list_result(rows: list[dict[str, Any]], fields: tuple[str, ...]) -> dict[str, Any]:
    return {
        "total": len(rows),
        "items": [{field: row.get(field) for field in fields} for row in rows],
    }


def show_leaf(name: str, entity: str, getter: Any) -> Leaf:
    return (name, f"show a {entity}", lambda a, c: getter(require_conn(c), a.id), ID_ARGS)


def active_leaf(name: str, entity: str, setter: Any) -> Leaf:
    return (
        name,
        f"set {entity} active",
        lambda a, c: actor_call(setter, c, a.id, active=a.active == "yes"),
        ACTIVE_ARGS,
    )


def update_leaf(name: str, entity: str, specs: tuple[ArgSpec, ...], updater: Any) -> Leaf:
    def handle(args: argparse.Namespace, conn: Conn | None) -> Any:
        values = {
            key: value for key, value in spec_values(args, specs).items() if value is not None
        }
        return actor_call(updater, conn, args.id, **values)

    return (name, f"update {entity}", handle, args_with(specs, ID, required=("id",)))


def register_group(
    subparsers: Any, group: str, help_text: str, dest: str, leaves: tuple[Leaf, ...]
) -> None:
    parser = subparsers.add_parser(group, help=help_text)
    sub = parser.add_subparsers(dest=dest, required=True)
    for name, leaf_help, handler, configure in leaves:
        leaf = sub.add_parser(name, help=leaf_help)
        configure(leaf)
        leaf.set_defaults(handler=handler)


def _serialise(value: Any) -> Any:
    if is_dataclass(value) and not isinstance(value, type):
        return asdict(value)
    return value


def run(
    argv: list[str] | None, parser: argparse.ArgumentParser, connect: Callable[[str], Conn]
) -> int:
    args = parser.parse_args(argv)
    handler: Handler | None = getattr(args, "handler", None)
    if handler is None:
        parser.print_help()
        return 2
    conn: Conn | None = None
    try:
        if getattr(args, "database", None):
            conn = connect(args.database)
        result = handler(args, conn)
    except ValidationError as error:
        record_command(getattr(args, "command", "") or "", "validation")
        print(json.dumps({"error": error.code, "message": error.message}), file=sys.stderr)
        return 2
    except (ConflictError, NotFoundError) as error:
        record_command(getattr(args, "command", "") or "", "conflict")
        print(json.dumps({"error": error.code, "message": error.message}), file=sys.stderr)
        return 1
    except PromptbookError as error:
        record_command(getattr(args, "command", "") or "", "error")
        print(json.dumps({"error": error.code, "message": error.message}), file=sys.stderr)
        return 1
    finally:
        if conn is not None:
            conn.close()
    record_command(getattr(args, "command", "") or "", "ok")
    print(json.dumps(_serialise(result), indent=2, default=str))
    if isinstance(result, dict) and result.get("status") == "unhealthy":
        return 1
    return 0
