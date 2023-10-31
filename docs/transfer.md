# Import, export, and backup

Only allowlisted tables move, and only allowlisted
columns within them; the audit log never exports.
Import isolates each row behind a savepoint: one bad
row is reported with its index and error code, never
silently skipped, and never takes the good rows down.

```bash
promptbook transfer export --table patrons \
  --path patrons.json
promptbook transfer export --table patrons \
  --path patrons.csv --format csv
promptbook transfer import --table patrons \
  --path patrons.json
promptbook transfer backup --path backup.json
promptbook transfer restore --path backup.json \
  --verify-only yes
promptbook transfer restore --path backup.json
promptbook transfer audit --actor sam --limit 20
```

A backup bundle carries every exportable table, row
counts, the schema version, and a SHA-256 checksum of
its canonical contents. Restore verifies the checksum
before importing anything, so a tampered or truncated
bundle is refused whole.

Roles are explicit grants: an actor cannot grant
themselves a role, and the creator of a record cannot
approve their own work.

```bash
promptbook actor-roles add --subject jo --role finance
promptbook actor-roles holders
promptbook actor-roles for-actor --actor jo
```
