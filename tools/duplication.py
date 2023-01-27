"""Duplication measurement gate.

Counts non-blank, non-comment Python lines under src/ and
tests/, reports exact duplicate-line percentages (raw and
filtered of structural lines such as imports and returns of
literals), and repeated six-line blocks. The filtered
ceiling ratchets down only: never raise it to make a red
gate green.
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILTERED_CEILING = 20.0
BLOCK = 6


def python_files() -> list[Path]:
    files: list[Path] = []
    for base in (ROOT / "src", ROOT / "tests"):
        files.extend(sorted(base.rglob("*.py")))
    return files


def meaningful_lines(path: Path) -> list[str]:
    lines: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            lines.append(line)
    return lines


def is_structural(line: str) -> bool:
    prefixes = ("import ", "from ", "return ", ")", "]", "}", "else:", "try:")
    return line.startswith(prefixes) or len(line) < 12


def duplicate_share(lines: list[str]) -> float:
    counts = Counter(lines)
    duplicated = sum(count - 1 for count in counts.values() if count > 1)
    return 100.0 * duplicated / max(len(lines), 1)
