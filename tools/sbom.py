"""Emit a CycloneDX SBOM from the committed lockfile.

The lockfile is the source of truth for resolved versions;
the project itself is excluded. Needs Python 3.11+ tomllib.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import tomllib

ROOT = Path(__file__).resolve().parent.parent


def components(lock: dict[str, Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for package in lock.get("package", []):
        source = package.get("source", {})
        if "editable" in source or "virtual" in source:
            continue
        name, version = package["name"], package["version"]
        component: dict[str, Any] = {
            "type": "library",
            "name": name,
            "version": version,
            "purl": f"pkg:pypi/{name}@{version}",
        }
        sdist = package.get("sdist", {})
        digest = str(sdist.get("hash", ""))
        if digest.startswith("sha256:"):
            component["hashes"] = [{"alg": "SHA-256", "content": digest[7:]}]
        result.append(component)
    unique = {(item["name"], item["version"]): item for item in result}
    return [unique[key] for key in sorted(unique)]


def build(lock_path: Path) -> dict[str, Any]:
    lock = tomllib.loads(lock_path.read_text(encoding="utf-8"))
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "version": 1,
        "metadata": {"component": {"type": "application", "name": "promptbook"}},
        "components": components(lock),
    }


def main(argv: list[str]) -> int:
    lock_path = Path(argv[1]) if len(argv) > 1 else ROOT / "lockfile.toml"
    print(json.dumps(build(lock_path), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
