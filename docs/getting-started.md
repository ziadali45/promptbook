# Getting started

Promptbook stores everything in one SQLite database. Initialise
it, add a production, add people, and schedule rehearsals:

```text
promptbook --database promptbook.db init
promptbook productions add --code PROD-HAMLET --title Hamlet \
  --playwright "William Shakespeare" --opens-on 2027-03-01 \
  --closes-on 2027-03-20
promptbook productions status --id 1 --status casting
promptbook people add --code PER-ADA --name "Ada Lovelace" \
  --kind actor
promptbook rehearsals schedule --id 1 --rehearsal-on 2027-02-01 \
  --starts-at 18:00 --ends-at 21:00 --venue "Studio 1" \
  --called-by sam --focus "Act 1"
promptbook rehearsals between --since 2027-02-01 \
  --until 2027-02-28
```

Every command prints JSON. Exit code 0 means answered, 1 means
a conflict or missing record, and 2 means unusable input.
Invalid values are refused with a stable error code; nothing
is silently clamped or defaulted.
