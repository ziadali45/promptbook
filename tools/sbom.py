"""Emit a CycloneDX SBOM from the committed uv.lock.

The lockfile is the source of truth for resolved versions;
the project itself is excluded. Needs Python 3.11+ tomllib.
"""

from __future__ import annotations

from typing import Any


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
