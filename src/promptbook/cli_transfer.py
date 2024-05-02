"""Import/export CLI leaves."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from promptbook import transfer
from promptbook.cli_core import list_result
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_specs import ArgSpec, Leaf, args_with, defaulted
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


def _import(args: argparse.Namespace, conn: Conn | None) -> dict[str, Any]:
    text = _read(args.path)
    if args.format == "csv":
        rows: list[Any] = transfer.parse_csv(args.table, text)
    else:
        rows = transfer.parse_json(text)
    return transfer.import_rows(_conn(conn), args.table, rows, actor="cli")


def _backup(args: argparse.Namespace, conn: Conn | None) -> dict[str, Any]:
    bundle = transfer.backup_bundle(_conn(conn))
    written = _write(args.path, json.dumps(bundle, indent=2, sort_keys=True))
    return {
        **written,
        "schema_version": bundle["schema_version"],
        "sha256": bundle["sha256"],
        "counts": bundle["counts"],
    }


def _restore(args: argparse.Namespace, conn: Conn | None) -> dict[str, Any]:
    try:
        bundle = json.loads(_read(args.path))
    except json.JSONDecodeError as exc:
        raise validation("backup_invalid", f"invalid JSON: {exc.msg}") from exc
    if args.verify_only == "yes":
        return transfer.verify_bundle(bundle)
    return transfer.restore_bundle(_conn(conn), bundle, actor="cli")


TRANSFER_LEAVES: tuple[Leaf, ...] = (
    (
        "export",
        "export a table to a file",
        _export,
        args_with((_TABLE, _PATH, _FORMAT), required=("table", "path")),
    ),
    (
        "import",
        "import a table from a file",
        _import,
        args_with((_TABLE, _PATH, _FORMAT), required=("table", "path")),
    ),
    (
        "backup",
        "write a checksummed backup bundle",
        _backup,
        args_with((_PATH,), required=("path",)),
    ),
    (
        "restore",
        "restore or verify a backup bundle",
        _restore,
        args_with(
            (_PATH, ("verify_only", "choice", ("yes", "no"))),
            required=("path",),
        ),
    ),
    (
        "audit",
        "recent audit trail entries",
        lambda a, c: list_result(
            transfer.audit_trail(
                _conn(c), actor=a.actor, entity=a.entity, limit=defaulted(a.limit, 50)
            ),
            ("id", "actor", "action", "entity", "entity_id", "created_at"),
        ),
        args_with(
            (
                ("actor", "text", None),
                ("entity", "text", None),
                ("limit", "int", None),
            ),
        ),
    ),
)
