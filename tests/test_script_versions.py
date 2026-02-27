"""Script versions: issuing supersedes the prior draft."""

from __future__ import annotations

import sqlite3

from tests.conftest import act

from promptbook.productions import Production
from promptbook.script_versions import (
    get_script_version,
    issue_script_version,
    script_version_summary,
)


def test_issue_supersedes(db: sqlite3.Connection, show: Production) -> None:
    first = act(
        issue_script_version,
        db,
        show.id,
        version_label="draft 1",
        issued_on="2027-01-10",
        page_count=120,
    )
    second = act(
        issue_script_version,
        db,
        show.id,
        version_label="draft 2",
        issued_on="2027-02-01",
        page_count=112,
        change_summary="cut act two scene",
    )
    assert get_script_version(db, first.id).status == "superseded"
    assert second.status == "issued"
    summary = script_version_summary(db, show.id)
    assert summary["current_label"] == "draft 2"
    assert summary["page_change"] == -8
    assert summary["superseded"] == 1
