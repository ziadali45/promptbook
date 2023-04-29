# Contributing

## Setup

```text
pip install -e ".[dev]"
pytest
```

## Gates

Every change keeps these green:

```text
ruff check .
ruff format --check .
mypy
python tools/duplication.py --check
python tools/editorconfig_check.py
coverage run -m pytest
coverage report
```

Branch coverage is gated at 97%. The duplication ceiling
ratchets down only; never raise it to make a red gate
green.

## Conventions

- One real, self-contained change per commit, with a
  conventional-commit message (`feat:`, `fix:`,
  `refactor:`, `test:`, `docs:`, `chore:`, `ci:`).
- When a refactor replaces code, delete the superseded
  body in the same commit.
- Migrations are append-only: add the next numbered
  migration and extend the `TABLES` allowlist together.
  Never edit a migration that has shipped.
- New families follow the existing shape: domain module
  with a declared `Family`, CLI leaves in a `cli_*`
  module, domain tests plus a CLI round-trip test, and a
  guide under `docs/`.
- Invalid input fails loudly with a stable error code.
  Do not clamp, default, or skip bad values.
- Money is integer USD cents; parse decimal strings
  exactly and refuse fractional cents.
