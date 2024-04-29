"""Analytics docs only name commands the parser really has."""

from __future__ import annotations

import re
from pathlib import Path

from promptbook.cli import build_parser

DOC = Path(__file__).resolve().parent.parent / "docs" / "analytics.md"


def _documented_leaves() -> set[str]:
    text = DOC.read_text(encoding="utf-8")
    return set(re.findall(r"promptbook analytics ([a-z-]+)", text))


def _parser_leaves() -> set[str]:
    parser = build_parser()
    leaves: set[str] = set()
    for action in parser._actions:
        choices = getattr(action, "choices", None) or {}
        analytics = choices.get("analytics")
        if analytics is None:
            continue
        for sub in analytics._actions:
            leaves.update(getattr(sub, "choices", None) or {})
    return leaves


def test_documented_analytics_commands_exist() -> None:
    documented = _documented_leaves()
    assert documented, "docs should name at least one analytics command"
    assert documented <= _parser_leaves()


def test_dashboard_and_ageing_are_documented() -> None:
    documented = _documented_leaves()
    assert {"dashboard", "invoice-ageing", "cover-depth"} <= documented
