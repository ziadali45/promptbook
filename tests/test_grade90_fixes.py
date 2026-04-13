"""Grade-90 fixes: CLI split, coverage artifact, security pins."""

from __future__ import annotations

from pathlib import Path

from promptbook.cli_core_depth import CORE_REPORT_LEAVES
from promptbook.cli_front_depth import FRONT_DEPTH_LEAVES
from promptbook.cli_show_depth import SHOW_DEPTH_LEAVES

ROOT = Path(__file__).resolve().parent.parent


def test_cli_leaf_tables_stay_reviewable() -> None:
    for name in ("cli_core_depth.py", "cli_show_depth.py", "cli_front_depth.py"):
        lines = (ROOT / "src" / "promptbook" / name).read_text().splitlines()
        assert len(lines) < 500, name
    names = {leaf[0] for leaf in CORE_REPORT_LEAVES + SHOW_DEPTH_LEAVES + FRONT_DEPTH_LEAVES}
    assert {"house-report", "laundry-send", "first-aid-summary"} <= names


def test_coverage_json_published() -> None:
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text()
    assert "coverage json -o coverage.json" in ci
    assert "coverage.json" in ci.split("Publish coverage artifact", 1)[1]


def test_security_pinning_tests_named() -> None:
    security = (ROOT / "SECURITY.md").read_text()
    for name in (
        "test_database_file_is_owner_only",
        "test_tables_allowlist_covers_schema",
        "test_search_wildcards_are_literal",
        "test_migration_checksum_tamper_refused",
    ):
        assert name in security
