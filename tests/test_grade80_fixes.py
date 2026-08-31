"""Grade-80 verified fixes: env example, doctor, troubleshooting."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_env_example_carries_no_secret_values() -> None:
    entries = {}
    for raw_line in (ROOT / ".env.example").read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            entries[key.strip()] = value.strip()
    assert entries["SENTRY_DSN"] == ""
    secret_like = ("KEY", "TOKEN", "SECRET", "PASSWORD", "DSN")
    for key, value in entries.items():
        if any(marker in key for marker in secret_like):
            assert value == "", f"{key} must ship empty in .env.example"


def test_troubleshooting_guide_is_linked() -> None:
    guide = (ROOT / "docs" / "troubleshooting.md").read_text(encoding="utf-8")
    index = (ROOT / "docs" / "index.md").read_text(encoding="utf-8")
    assert "doctor --as-of" in guide
    assert "period_closed" in guide
    assert "(troubleshooting.md)" in index


def test_ci_publishes_coverage_artifact() -> None:
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "coverage xml" in workflow
    assert "upload-artifact" in workflow
    assert "coverage-reports" in workflow
