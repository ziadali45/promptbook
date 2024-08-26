"""Negative-path CLI tests for transfer and actor roles."""

from __future__ import annotations

from pathlib import Path

from conftest import CliRunner


def test_transfer_cli_refusals(cli: CliRunner, tmp_path: Path) -> None:
    missing = tmp_path / "nope.json"
    cli.fails(2, "transfer", "import", "--table", "productions", "--path", str(missing))
    out = tmp_path / "out.json"
    cli.fails(2, "transfer", "export", "--table", "not_a_table", "--path", str(out))
    cli.ok(
        "productions",
        "add",
        "--code",
        "PROD-TAMPER",
        "--title",
        "Tamper Target",
        "--playwright",
        "Jo",
        "--opens-on",
        "2027-03-01",
        "--closes-on",
        "2027-03-20",
    )
    bundle = tmp_path / "bundle.json"
    cli.ok("transfer", "backup", "--path", str(bundle))
    text = bundle.read_text(encoding="utf-8")
    bundle.write_text(text.replace("Tamper Target", "Tampered Title", 1), encoding="utf-8")
    cli.fails(1, "transfer", "restore", "--path", str(bundle), "--verify-only", "yes")


def test_actor_role_cli_refusals(cli: CliRunner) -> None:
    grant = cli.ok("actor-roles", "add", "--subject", "sam", "--role", "box_office")
    assert grant["actor"] == "sam"
    assert grant["granted_by"] == "cli"
    cli.fails(1, "actor-roles", "add", "--subject", "sam", "--role", "box_office")
    cli.fails(1, "actor-roles", "add", "--subject", "cli", "--role", "admin")
