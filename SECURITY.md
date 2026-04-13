# Security

Promptbook is a local-first, single-user command line
application. It stores one SQLite database on the machine
where it runs; there is no server, no network listener,
and no multi-user authentication.

## Trust boundaries

- **Trusted:** the operator running the CLI and the
  database file they point it at.
- **Untrusted:** command line arguments and any imported
  data. All values reach SQL as bound parameters; SQL
  identifiers come only from the closed allowlist in
  `src/promptbook/tables.py`.
- **Actor field:** every mutation records an actor string
  in the audit log. The actor is caller-asserted
  attribution, not authentication: anyone who can run the
  CLI can assert any actor. Treat the audit log as a
  record of what was claimed, not proof of who acted.

## Personal data

The database can hold personal data in cleartext: people
names, emails, and phone numbers; venue contact details;
ticket buyer names and emails. The database file is
created with owner-only permissions (`0600`). Backups and
exports inherit whatever protection you give them —
encrypt them before moving them off the machine, and
delete buyer contact details when your retention period
ends.

## Secrets

No secrets are stored in the repository or the database.
Error tracking reads `SENTRY_DSN` from the environment
only and is disabled when it is unset. Never commit a
real `.env` file; `.env.example` documents the variables
without values.

## Abuse cases

- **Release supply chain:** the release workflow runs only
  on version tags, re-runs the test suite, verifies the tag
  matches the package version, and publishes through OIDC
  trusted publishing, so no long-lived registry token
  exists to steal. All third-party actions are pinned by
  commit SHA; a moved tag cannot change what runs.
- **Database file theft:** the file is owner-only, but
  anyone with the operator's account can read it. There is
  no encryption at rest; protect the machine account and
  encrypt backups before they leave it.
- **Malicious import data:** imported rows are untrusted
  input. Values are bound as parameters, identifiers come
  from the allowlist, and domain guards refuse out-of-range
  money, dates, and status transitions.
- **Audit forgery:** the actor string is caller-asserted,
  so a local user can forge attribution. The audit log is
  evidence of claims, not of identity.

## Reporting

Report suspected vulnerabilities privately to the
maintainer rather than in a public issue, with steps to
reproduce against a throwaway database.

## Threat model

| Asset | Actor | Control |
| --- | --- | --- |
| Database file | Other local users | Owner-only `0600` permissions |
| Imported rows | Malicious or corrupt files | Allowlisted tables/columns, bound parameters, per-row savepoints with error report |
| Backup bundles | Tampering in transit | SHA-256 checksum verified before restore |
| Audit log | Actor spoofing | Caller-asserted attribution, documented as non-authentication |
| Role grants | Self-escalation | Self-grant refused; creator cannot approve own record |
| Search terms | SQL injection via wildcards | Bound LIKE parameters with escaped `%`/`_`, register allowlist |
| Media rights | Use after rights lapse | Usage refused past `rights_until` or for retired assets |
| Vehicle bookings | Use past insurance/inspection | Booking refused beyond cover expiry; overlaps refused |
| Metrics and logs | Record detail reaching stderr, Sentry, or a log aggregator | Metrics expose counts only; Sentry is disabled without `SENTRY_DSN`; treat logs as personal data |
| Database path | Symlink or world-readable copied backup | `0600` is enforced on the opened path at creation/init; verify ownership and permissions after copying or restoring |

These controls are exercised by tests:
`tests/test_grade40_fixes.py` pins the owner-only database
mode and transaction rollback/savepoint behaviour;
`tests/test_grade60_fixes.py` pins CLI registry coverage,
the schema allowlist, literal search wildcards, and
migration checksum tamper refusal; media, vehicle, seating,
and permission tests pin rights lapse, cover expiry,
capacity, and self-grant refusal; transfer tests pin
SHA-256 bundle verification before restore. CI also runs a
tracked-file secret scan and `pip-audit` on every change.

Exact pinning tests include
`test_database_file_is_owner_only`,
`test_nested_mutation_savepoint_keeps_outer_work`,
`test_tables_allowlist_covers_schema`,
`test_search_wildcards_are_literal`, and
`test_migration_checksum_tamper_refused`; renaming or
deleting one should be treated as dropping the control
it pins until a replacement test is named here.

Rotate `SENTRY_DSN` by issuing a new DSN in the provider
and updating the environment; no other secret exists to
rotate. Retain backups only as long as the underlying
records are retained, then delete them with the records.
