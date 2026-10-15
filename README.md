# Promptbook

Operations management for a theatre company: productions,
rehearsals, casting, props and costumes, venues, touring, and
the people who make a show happen.

Promptbook is a local-first command line application backed by
SQLite. It records what a production needs, who is doing it,
where it happens, and whether it is ready — without spreadsheets
drifting out of sync with the rehearsal room.

## What it covers

- **Productions and people** — shows moving from planned to
  closed, and the actors, crew, and creatives behind them.
- **Casting** — roles with billing order, offers, acceptances,
  covers, and a casting board per production.
- **Rehearsals** — calls against a production with time guards.
- **Venues** — capacity, stage dimensions, bookings with
  overlap and blackout guards, and utilisation reports.
- **Props and costumes** — registers with condition and
  location, assignments with availability guards, fittings,
  cleaning queues, and costume plots.
- **Performances and ticketing** — scheduled performances,
  ticket types, and box-office sales in exact USD cents.

## Quick start

```text
promptbook --database promptbook.db init
promptbook productions add --code PROD-HAMLET --title Hamlet \
  --opens-on 2027-03-01 --closes-on 2027-03-20
promptbook people add --code PER-ADA --name "Ada Lovelace"
promptbook roles add --id 1 --code ROLE-HAMLET --name Hamlet \
  --kind principal --billing-order 1
promptbook castings offer --role-id 1 --person-id 1
promptbook castings status --id 1 --status accepted
promptbook castings board --id 1
```

First-run checklist:

1. Install with `pip install -e ".[dev]"` (or use the container image).
2. Initialise a database file; it is created owner-only (`0600`).
3. Add one production, one person, and one role as above.
4. Offer and accept a casting, then read the casting board.
5. Run `promptbook healthcheck` and
   `promptbook analytics dashboard --as-of 2027-03-01`.
6. Back up with the transfer export before experimenting;
   see [Import, export, and backup](docs/transfer.md).

Every command prints JSON. Exit code 0 means answered, 1 means
a conflict or missing record, and 2 means unusable input.
Invalid values are refused with a stable error code; nothing
is silently clamped or defaulted. Money is USD cents, parsed
exactly: `2500.00` is stored as `250000`, and fractional cents
are refused.

## Guides

- [Documentation index](docs/index.md)
- [Getting started](docs/getting-started.md)
- [Casting](docs/casting.md)
- [Venues](docs/venues.md)
- [Props and costumes](docs/inventory.md)
- [Performances and ticketing](docs/ticketing.md)
- [Rehearsals](docs/rehearsals.md)
- [Production depth](docs/production-depth.md)
- [People depth](docs/people-depth.md)
- [Touring](docs/touring.md)
- [Finance](docs/finance.md)
- [Audience and front of house](docs/audience.md)
- [Technical and stage management](docs/technical.md)
- [Marketing](docs/marketing.md)
- [Company operations](docs/company.md)
- [Commissions, seating, music, procurement, privacy, gala, fixed assets, analytics](docs/depth.md)
- [Wigs and fittings](docs/wigs.md)
- [Pit musicians](docs/musicians.md)
- [Special effects](docs/effects.md)
- [Rigging systems](docs/rigging.md)
- [Surtitle scripts](docs/surtitles.md)
- [Legacy pledges](docs/legacies.md)
- [Co-productions](docs/coproductions.md)
- [Volunteers](docs/volunteers.md)
- [Production archive](docs/archive.md)
- [Utility meters](docs/utilities.md)
- [Import, export, and backup](docs/transfer.md)
- [Analytics](docs/analytics.md)
- [Error codes](docs/errors.md)
- [Architecture](docs/architecture.md)
- [Security](SECURITY.md)
- [Contributing](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)

## Development

```text
pip install -e ".[dev]"
pytest
ruff check .
mypy
python tools/duplication.py --check
```

`promptbook healthcheck` (alias `health`) reports database
health as JSON and exits non-zero when unhealthy; the
container image uses it as its `HEALTHCHECK`. Structured logs
go to stderr, error tracking activates only when `SENTRY_DSN`
is set, and `promptbook metrics` prints Prometheus counters.

## Container and devcontainer

The image builds with locked dependencies, runs as a
non-root user, and keeps the database on the `/data`
volume (`PROMPTBOOK_DB=/data/promptbook.db`):

```text
docker build -t promptbook .
docker run --rm -v promptbook-data:/data promptbook init
docker run --rm -v promptbook-data:/data promptbook healthcheck
```

For development, open the repo in the provided
devcontainer (`.devcontainer/devcontainer.json`): it
installs dependencies and runs `pip install -e ".[dev]"` on creation, with
Ruff and pytest wired into the editor.

## Usage

Every invocation takes `--database PATH` before the command
group; without it, `promptbook.db` in the working directory
is used. Command groups mirror the company's departments:
`productions`, `people`, `rehearsals`, `castings`, `venues`,
`performances`, `tickets`, `budgets`, `invoices`, `tours`,
`analytics`, and the registers documented in the guides.
Run `promptbook <group> --help` for the leaves in a group
and `promptbook <group> <leaf> --help` for its flags.

Mutations are recorded with an actor and a timestamp, and
each register refuses duplicate, out-of-order, or
over-capacity input with a stable error code instead of
repairing it silently. Reports never mutate: summaries,
boards, and dashboards are read-only queries over the same
tables the registers write.

## Environment

Configuration is deliberately small; see `.env.example`.

- `PROMPTBOOK_DB` — database path used by the container
  entrypoint (default `/data/promptbook.db` there).
- `PROMPTBOOK_LOG_LEVEL` — structured log level on stderr
  (`DEBUG`, `INFO`, `WARNING`, `ERROR`; default `INFO`).
- `SENTRY_DSN` — when set, unhandled errors are reported
  to Sentry; unset means no network traffic at all.

There are no other required settings and no secrets in the
database file itself, which is created owner-only (`0600`).

## Deployment

The supported deployment is the container image above or a
locked `pip install` checkout on any Python 3.10+ host. The
database is a single SQLite file: back it up by copying it
while no command is running, or use the transfer export in
[Import, export, and backup](docs/transfer.md). Upgrades
apply numbered migrations in place on the next command;
downgrading past a migration is not supported, so keep the
pre-upgrade copy until the new version has answered a
`healthcheck` and a dashboard query.

## API contract

The CLI is the API: one JSON object per invocation on
stdout, diagnostics on stderr, and exit codes 0 (answered),
1 (conflict or missing record), and 2 (unusable input).
Error objects carry a stable `error` code from
[Error codes](docs/errors.md); scripts should branch on the
code, never on the human-readable message. Money fields are
integer USD cents, dates are ISO `YYYY-MM-DD`, and shares
are integer basis points, so consumers never re-parse
floats. The Python package mirrors the CLI one function per
leaf for embedding, with the same guards and error codes.

## Licence

MIT. See [LICENSE](LICENSE).
