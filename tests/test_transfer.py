"""Import, export, backup, audit."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from conftest import CliRunner, act, make_production, raises_code
from promptbook.store import init_db
from promptbook.transfer import (
    audit_trail,
    backup_bundle,
    export_rows,
    import_rows,
    parse_csv,
    parse_json,
    render_csv,
    render_json,
    restore_bundle,
    verify_bundle,
)


def test_import_isolates_bad_rows(db: sqlite3.Connection) -> None:
    make_production(db)
    rows = [
        {"code": "PAT-ADA", "name": "Ada"},
        {"code": "PAT-BAD", "name": "Bad", "nope": 1},
        {"code": "PAT-ADA", "name": "Duplicate"},
        {"code": "PAT-BO", "name": "Bo"},
    ]
    result = import_rows(db, "patrons", rows, actor="sam", now="2027-01-01T09:00:00+00:00")
    assert len(result["imported"]) == 2
    assert [error["row"] for error in result["errors"]] == [1, 2]
    assert result["errors"][0]["code"] == "import_column_unknown"
    exported = export_rows(db, "patrons")
    assert [row["code"] for row in exported] == ["PAT-ADA", "PAT-BO"]
    assert parse_json(render_json(exported))[0]["code"] == "PAT-ADA"
    csv_rows = parse_csv("patrons", render_csv("patrons", exported))
    assert csv_rows[1]["code"] == "PAT-BO"
    with raises_code("table_unknown"):
        export_rows(db, "audit_log")
    with raises_code("import_json_invalid"):
        parse_json("{nope")


def test_backup_verify_and_audit(db: sqlite3.Connection) -> None:
    make_production(db)
    bundle = backup_bundle(db)
    assert bundle["integrity_ok"] is True
    assert bundle["counts"]["productions"] == 1
    assert verify_bundle(bundle)["verified"] is True
    bundle["tables"]["productions"][0]["name"] = "Tampered"
    with raises_code("backup_checksum"):
        verify_bundle(bundle)
    trail = audit_trail(db, actor="sam", limit=5)
    assert trail and trail[0]["actor"] == "sam"
    with raises_code("paging_invalid"):
        audit_trail(db, limit=0)


def test_transfer_cli(cli: CliRunner, tmp_path: Path) -> None:
    cli.ok("productions", "add", "--code", "PROD-HAM", "--title", "Hamlet")
    out = tmp_path / "productions.json"
    exported = cli.ok("transfer", "export", "--table", "productions", "--path", str(out))
    assert exported["rows"] == 1
    bundle = tmp_path / "backup.json"
    backed = cli.ok("transfer", "backup", "--path", str(bundle))
    assert backed["counts"]["productions"] == 1
    verified = cli.ok("transfer", "restore", "--path", str(bundle), "--verify-only", "yes")
    assert verified["verified"] is True
    assert cli.ok("transfer", "audit", "--limit", "3")["total"] >= 1


def test_restore_into_fresh_database(db: sqlite3.Connection, tmp_path: Path) -> None:
    make_production(db)
    bundle = backup_bundle(db)
    fresh = init_db(str(tmp_path / "fresh.db"))
    try:
        result = restore_bundle(fresh, bundle, actor="sam")
        assert result["tables"]["productions"]["imported"]
        assert export_rows(fresh, "productions")[0]["code"] == "PROD-HAMLET"
        with raises_code("backup_invalid"):
            restore_bundle(fresh, {"tables": {"nope": []}}, actor="sam")
    finally:
        fresh.close()


def test_transfer_cli_import_and_errors(cli: CliRunner, tmp_path: Path) -> None:
    source = tmp_path / "patrons.csv"
    source.write_text("code,name\nPAT-ADA,Ada\nPAT-BO,Bo\n", encoding="utf-8")
    imported = cli.ok(
        "transfer",
        "import",
        "--table",
        "patrons",
        "--path",
        str(source),
        "--format",
        "csv",
    )
    assert len(imported["imported"]) == 2
    assert imported["errors"] == []
    out = tmp_path / "patrons.csv"
    exported = cli.ok(
        "transfer",
        "export",
        "--table",
        "patrons",
        "--path",
        str(out),
        "--format",
        "csv",
    )
    assert exported["rows"] == 2
    missing = cli.fails(
        2,
        "transfer",
        "import",
        "--table",
        "patrons",
        "--path",
        str(tmp_path / "missing.json"),
    )
    assert missing["error"] == "transfer_path_invalid"
    bad = tmp_path / "bad.json"
    bad.write_text("{nope", encoding="utf-8")
    refused = cli.fails(2, "transfer", "restore", "--path", str(bad))
    assert refused["error"] == "backup_invalid"


def test_transfer_parse_guards(db: sqlite3.Connection) -> None:
    with raises_code("import_csv_invalid"):
        parse_csv("patrons", "")
    with raises_code("import_column_unknown"):
        parse_csv("patrons", "code,nope\nPAT-ADA,1\n")
    with raises_code("import_json_invalid"):
        parse_json('{"code": "PAT-ADA"}')
    result = import_rows(
        db,
        "patrons",
        ["nope", {}],
        actor="sam",
        now="2027-01-01T09:00:00+00:00",
    )
    assert result["imported"] == []
    assert [error["code"] for error in result["errors"]] == [
        "import_row_invalid",
        "import_row_rejected",
    ]
    trail = audit_trail(db, entity="patrons", limit=5)
    assert trail[0]["action"] == "import"
