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
