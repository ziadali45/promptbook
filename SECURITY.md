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

## Reporting

Report suspected vulnerabilities privately to the
maintainer rather than in a public issue, with steps to
reproduce against a throwaway database.
