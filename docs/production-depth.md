# Production depth: budgets, planning, risks, rights

## Budgets

Budget lines track planned, committed, and actual amounts
in exact USD cents per category. A line moves
`draft -> approved -> frozen -> closed`; approval needs an
approver, and a frozen line cannot change.

```bash
promptbook budgets add --id 1 --category set \
  --planned-cents 1000.00 --committed-cents 800.00
promptbook budgets status --id 1 --status approved --approved-by Sam
promptbook budgets variance --id 1
```

Variance is planned minus actual; the owing column is
committed minus actual, so a category can look underspent
while already owing money.

## Milestones and readiness

```bash
promptbook milestones add --id 1 --name "First dress" --due-on 2027-02-20
promptbook milestones status --id 1 --status reached \
  --completed-on 2027-02-19
promptbook readiness add --id 1 --area set --item "Trap door tested"
promptbook readiness status --id 1 --status ready \
  --checked-by Sam --checked-on 2027-02-19
promptbook readiness report --id 1
```

Readiness sign-off needs a checker and a date. The report
gives the settled share per area; waived items count as
settled, blocked items are counted separately.

## Risks and decisions

Risks score likelihood times impact, each from 1 to 5.
The top report lists open and mitigating risks worst
first. Decisions are an append-only log with the decider
and rationale.

```bash
promptbook risks add --id 1 --title "Lead illness" \
  --likelihood 4 --impact 5
promptbook risks top --id 1
promptbook decisions add --id 1 --decided-on 2027-01-15 \
  --decision "Open a week later" --decided-by Sam
```

## Assignments and rights

Creative-team assignments bind a person to a production
with a responsibility and fee. Rights licences carry the
rights holder, territory, royalty in basis points, and
any advance; the royalty report applies the rate to
confirmed box-office sales.

```bash
promptbook assignments add --id 1 --person-id 2 \
  --responsibility director --fee-cents 5000.00
promptbook assignments team --id 1
promptbook rights add --id 1 --rights-holder "Estate" --royalty-bp 800
promptbook rights royalty --id 1
```
