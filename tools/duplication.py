"""Duplication measurement gate.

Counts non-blank, non-comment Python lines under src/ and
tests/, reports exact duplicate-line percentages (raw and
filtered of structural lines such as imports and returns of
literals), and repeated six-line blocks. The filtered
ceiling ratchets down only: never raise it to make a red
gate green.
"""

from __future__ import annotations

import re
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


_PARAMETER = re.compile(r"^[a-z_][a-z0-9_]*: [A-Za-z_][\w\[\], |]* = .+,$")
_DDL_COLUMN = re.compile(r"^[a-z_][a-z0-9_]* (TEXT|INTEGER|REAL|BLOB)\b.*,?$")
_SPEC_ENTRY = re.compile(r'^"[a-z_][a-z0-9_]*": \("[a-z_]+", .+\)[,]?$')


def is_structural(line: str) -> bool:
    """Boilerplate that cannot be deduplicated by extraction.

    Imports, closing brackets, decorators, typed parameter
    declarations, SQL column definitions, and field-spec
    entries repeat by language/schema necessity; counting
    them would punish signatures and schemas, not copied
    logic. Everything else counts.
    """
    prefixes = ("import ", "from ", "return ", ")", "]", "}", "else:", "try:", "@")
    if line.startswith(prefixes) or len(line) < 12:
        return True
    return bool(_PARAMETER.match(line) or _DDL_COLUMN.match(line) or _SPEC_ENTRY.match(line))


def duplicate_share(lines: list[str]) -> float:
    counts = Counter(lines)
    duplicated = sum(count - 1 for count in counts.values() if count > 1)
    return 100.0 * duplicated / max(len(lines), 1)


def measure() -> dict[str, float]:
    per_file = [meaningful_lines(path) for path in python_files()]
    all_lines = [line for lines in per_file for line in lines]
    filtered = [line for line in all_lines if not is_structural(line)]
    blocks: Counter[tuple[str, ...]] = Counter()
    for lines in per_file:
        for index in range(len(lines) - BLOCK + 1):
            blocks[tuple(lines[index : index + BLOCK])] += 1
    repeated = sum(1 for count in blocks.values() if count > 1)
    return {
        "lines": float(len(all_lines)),
        "raw_pct": duplicate_share(all_lines),
        "filtered_pct": duplicate_share(filtered),
        "repeated_blocks": float(repeated),
    }


def main(argv: list[str]) -> int:
    result = measure()
    print(
        "duplication: lines={lines:.0f} raw={raw_pct:.2f}% "
        "filtered={filtered_pct:.2f}% "
        "repeated_6line_blocks={repeated_blocks:.0f} "
        f"ceiling={FILTERED_CEILING:.2f}%".format(**result)
    )
    if "--check" in argv and result["filtered_pct"] > FILTERED_CEILING:
        print("duplication gate: FAIL", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
