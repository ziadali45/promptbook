"""SBOM generation from the committed lockfile."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _sbom() -> Any:
    if sys.version_info < (3, 11):
        pytest.skip("sbom tool needs tomllib (Python 3.11+)")
    spec = importlib.util.spec_from_file_location("sbom", ROOT / "tools" / "sbom.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_sbom_lists_locked_packages_once() -> None:
    bom = _sbom().build(ROOT / "lockfile.toml")
    assert bom["bomFormat"] == "CycloneDX"
    names = [(c["name"], c["version"]) for c in bom["components"]]
    assert len(names) == len(set(names))
    assert "promptbook" not in {name for name, _version in names}
    assert {"structlog", "sentry-sdk", "prometheus-client"} <= {name for name, _version in names}
    hashed = [c for c in bom["components"] if "hashes" in c]
    assert hashed and all(len(c["hashes"][0]["content"]) == 64 for c in hashed)
