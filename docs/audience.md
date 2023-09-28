# Audience and front of house

Patrons carry explicit per-channel consent, defaulting to
no. A patron only appears on a mailing export, or can
subscribe to a mailing list, for a channel they opted
into; withdrawing consent is an ordinary update.

```bash
promptbook patrons add --code PAT-ADA --name Ada \
  --email ada@example.org --consent-email yes
promptbook patrons mailing --channel email
promptbook memberships add --id 1 --starts-on 2027-01-01 \
  --ends-on 2027-12-31 --tier friend --fee-cents 50.00
promptbook memberships expiring --as-of 2027-12-01 --days 45
```

Group bookings need at least eight seats and, with access
bookings and confirmed ticket sales, cannot exceed the
performance capacity snapshot. Companion seats cannot
outnumber access seats.

```bash
promptbook group-bookings add --id 1 --organiser School \
  --seats 16 --deposit-cents 100.00
promptbook access-bookings add --id 1 --kind wheelchair \
  --seats 2 --companion-seats 2
promptbook group-bookings house --id 1
promptbook surveys add --id 1 --submitted-on 2027-03-10 \
  --rating 5 --recommend yes
promptbook surveys summary --id 1
```
