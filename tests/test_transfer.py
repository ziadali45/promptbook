"""Import, export, backup, audit."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from conftest import CliRunner, act, make_production, raises_code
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
