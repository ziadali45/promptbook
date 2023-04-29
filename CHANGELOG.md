# Changelog

All notable changes to Promptbook are recorded here. The
format follows Keep a Changelog and versions follow
semantic versioning.

## [Unreleased]

## [0.2.0] - 2026-12-28

### Added

- Casting: roles with billing order, offers, acceptance
  conflict rules, covers, casting board, uncast roles.
- Venues: register with capacity and stage dimensions,
  bookings with overlap and blackout guards, utilisation.
- Props and costumes: registers, assignments with
  availability guards, fittings, cleaning queue, plots.
- Performances and ticketing: scheduling with capacity
  snapshot, ticket types, box-office sales in exact USD
  cents with capacity and allocation guards.
- Healthcheck command with `health` alias, version and
  metrics commands, structured logging, opt-in error
  tracking, Prometheus counters.
- Container image, devcontainer, CI and release
  workflows, duplication and editorconfig gates.

### Changed

- Status transitions, grouped reporting, inventory, and
  CLI register leaves moved behind shared seams.
- Mutations are atomic under `BEGIN IMMEDIATE` with
  savepoint nesting; the database file is owner-only.

## [0.1.0] - 2026-12-28

### Added

- Productions, people, and rehearsal scheduling over a
  SQLite store with migrations and an audit log.
