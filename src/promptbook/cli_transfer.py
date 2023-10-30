"""Import/export CLI leaves."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from promptbook import transfer
from promptbook.cli_core import list_result
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_specs import ArgSpec, Leaf, args_with
from promptbook.errors import validation
from promptbook.store import Conn

_TABLE: ArgSpec = ("table", "text", None)
_PATH: ArgSpec = ("path", "text", None)
_FORMAT: ArgSpec = ("format", "choice", ("json", "csv"))


def _read(path: str) -> str:
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise validation("transfer_path_invalid", f"cannot read {path}") from exc


def _write(path: str, text: str) -> dict[str, Any]:
    try:
        Path(path).write_text(text, encoding="utf-8")
    except OSError as exc:
        raise validation("transfer_path_invalid", f"cannot write {path}") from exc
    return {"path": path, "bytes": len(text.encode())}


def _export(args: argparse.Namespace, conn: Conn | None) -> dict[str, Any]:
    rows = transfer.export_rows(_conn(conn), args.table)
    if args.format == "csv":
        text = transfer.render_csv(args.table, rows)
    else:
        text = transfer.render_json(rows)
    return {**_write(args.path, text), "table": args.table, "rows": len(rows)}
