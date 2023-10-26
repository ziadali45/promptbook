# Marketing

Campaign spend is refused outside the campaign window
and beyond its budget, so the channel report can be
trusted against the money actually authorised. Spend
needs a live or paused campaign.

```bash
promptbook campaigns add --code CAMP-SPRING --name Spring \
  --starts-on 2027-02-01 --ends-on 2027-03-31 \
  --budget-cents 1000.00
promptbook campaigns status --id 1 --status live
promptbook campaign-spend record --id 1 \
  --spent-on 2027-02-10 --channel social \
  --amount-cents 400.00 --attributed-cents 900.00
promptbook campaigns channels --id 1
promptbook campaigns summary --id 1
```

An outlet is invited once per performance; quotes are
only listed from reviewers who attended. A marketing
asset cannot be approved without naming the approver.

```bash
promptbook press invite --id 1 --outlet "Daily Stage" \
  --reviewer Jo
promptbook press status --id 1 --status confirmed
promptbook press status --id 1 --status attended
promptbook press quotes --id 1
promptbook assets add --code AST-POSTER --kind poster \
  --title Poster
promptbook assets status --id 1 --status in_review
promptbook assets status --id 1 --status approved \
  --approved-by Sam
```
