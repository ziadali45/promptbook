# Architecture

Promptbook is layered so domain rules never depend on the
CLI and SQL never leaks into presentation.

```text
cli.py            parser assembly, group registration
cli_*.py          per-family leaf tables
cli_core.py       handlers, JSON output, exit codes
cli_specs.py      argument specs, paging/choice arg seams
cli_register.py   generic register leaves
domain modules    productions, castings, venues, props,
                  costumes, performances, ticketing, ...
family.py         record family seam (create/get/page/...)
record.py         record primitives over one table
transitions.py    status-graph validation and application
reporting.py      grouped-count reporting seam
inventory.py      shared props/costumes inventory seam
store.py          connections, migrations, audit, mutation
tables.py         closed SQL identifier allowlist
validation.py     field specs, exact USD cents
errors.py         typed errors with stable codes
health.py         healthcheck report
observability.py  structlog, Sentry, Prometheus counters
```

## Rules the layers keep

- Domain modules declare a `Family` and bind wrappers;
  cross-entity rules (casting conflicts, venue overlaps,
  ticket capacity) live in the domain module that owns
  the invariant and run inside the write transaction.
- `mutation` in `store.py` is the only transaction
  boundary: outer mutations take `BEGIN IMMEDIATE`,
  nested ones join through a savepoint. Every mutation
  writes an audit event with a required actor.
- Migrations are append-only and contiguous from 1;
  never edit a shipped migration, add the next one and
  extend the `TABLES` allowlist in the same change.
- Money is integer USD cents. Decimal strings parse
  exactly; fractional cents are refused, never rounded.
- Errors carry stable codes. The CLI maps validation to
  exit 2, conflicts and missing records to exit 1, and
  answered commands to exit 0. Nothing is silently
  clamped, defaulted, or skipped.
- Config is injected or read at the CLI edge; domain code
  does not read the environment.
- There is no down-migration path: rollback means
  restoring a verified backup bundle into a fresh
  database (`transfer backup`, `transfer restore
  --verify-only yes`, then `transfer restore`). The
  bundle checksum is verified before anything imports,
  and the restore path is exercised by tests.
