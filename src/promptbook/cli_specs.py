"""Declarative CLI argument specs and leaf types.

A leaf is ``(name, help, handler, configure)``; argument
specs are ``(field, kind, rule)`` triples shared by the
per-family CLI modules. Split from ``cli_core`` so the
spec surface and the handler/runner surface can grow
independently.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
from typing import Any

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


def id_choice_args(field: str, choices: tuple[str, ...]) -> Configure:
    """Id + paging + one choice filter, for child listings."""

    def configure(parser: argparse.ArgumentParser) -> None:
        id_paging(parser)
        parser.add_argument("--" + field.replace("_", "-"), choices=choices)

    return configure


def active_choice_args(field: str, choices: tuple[str, ...]) -> Configure:
    """Active flag + paging + one choice filter, for registers."""

    def configure(parser: argparse.ArgumentParser) -> None:
        list_args((ACTIVE,))(parser)
        parser.add_argument("--" + field.replace("_", "-"), choices=choices)

    return configure


def defaulted(value: int | None, fallback: int) -> int:
    """Fallback only when the flag was omitted.

    ``value or fallback`` would silently replace an explicit
    zero, hiding invalid input the domain should refuse.
    """
    return fallback if value is None else value
