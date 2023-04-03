"""Check tracked text files honour .editorconfig basics.

Every tracked text file must end with a newline, use LF
line endings, and carry no trailing whitespace. Binary and
generated files (uv.lock) are skipped.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP = {"uv.lock"}
TEXT_SUFFIXES = {
    ".py",
    ".md",
    ".toml",
    ".yml",
    ".yaml",
    ".json",
    ".txt",
    ".cfg",
    ".example",
}


def tracked_files() -> list[Path]:
    git = shutil.which("git") or "git"
    output = subprocess.run(  # noqa: S603 - fixed argv, no shell
        [git, "ls-files"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [ROOT / line for line in output.splitlines() if line]


def problems(path: Path) -> list[str]:
    special = {".editorconfig", ".gitignore", "Dockerfile"}
    if (path.name in SKIP or path.suffix not in TEXT_SUFFIXES) and (
        path.name not in special
    ):
        return []
    data = path.read_bytes()
    found: list[str] = []
    if data and not data.endswith(b"\n"):
        found.append("missing final newline")
    if b"\r\n" in data:
        found.append("CRLF line endings")
    for number, line in enumerate(data.split(b"\n"), start=1):
        if line != line.rstrip():
            found.append(f"trailing whitespace on line {number}")
            break
    return found


def main() -> int:
    failures = 0
    for path in tracked_files():
        for problem in problems(path):
            print(f"{path.relative_to(ROOT)}: {problem}")
            failures += 1
    if failures:
        print(f"editorconfig check: {failures} problem(s)")
        return 1
    print("editorconfig check: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
