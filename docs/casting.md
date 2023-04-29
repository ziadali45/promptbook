# Casting

Roles belong to a production. Add the parts first, then
offer them to people and record who accepts.

```text
promptbook roles add --id 1 --code ROLE-HAMLET \
  --name Hamlet --kind principal --billing-order 1
promptbook roles list --id 1
promptbook castings offer --role-id 1 --person-id 1 \
  --fee-cents 2500.00
promptbook castings status --id 1 --status accepted
promptbook castings board --id 1
promptbook castings uncast --id 1
promptbook castings commitments --id 1
```

Fees are exact USD amounts: `2500.00` is stored as
250000 cents, and fractional cents are refused.

## Rules

- Role codes are unique inside their production.
- A person cannot hold two live castings for one role.
- Accepting a non-cover casting fails when the role
  already has an accepted non-cover casting.
- A person may hold only one accepted principal role
  per production. Covers (`--is-cover yes`) are exempt:
  they exist to step in for a principal.
- Declined and withdrawn castings are terminal; make a
  new offer instead of reviving one.
- The casting board lists every active role in billing
  order with its accepted casting, and `uncast` lists
  roles still missing one.
