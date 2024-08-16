# Company operations

Auditions, payroll, gift vouchers, insurance, literary
submissions, workshops, storage, access keys, and sponsors:
the running of the company around the productions.

## Auditions

A session belongs to a production and optionally one role.
Bookings respect session capacity and slot windows; scores
and casting decisions need a seen auditionee.

```bash
promptbook audition-sessions add --id 1 --session-on 2027-02-10 \
  --starts-at 10:00 --ends-at 13:00 --capacity 12
promptbook auditionees add --id 1 --name "Nia" --slot-at 10:15
promptbook auditionees status --id 1 --status seen
promptbook auditionees score --id 1 --score 88
promptbook auditionees decide --id 1 --decision offered
promptbook audition-sessions board --id 1
```

## Payroll

A run covers one pay period. Payslip net is always gross
minus deductions, derived never entered. Lines lock once
the run is approved, and an empty run cannot be approved.

```bash
promptbook payroll-runs add --code PAY-2027-03 \
  --period-start 2027-03-01 --period-end 2027-03-31
promptbook payslip-lines add --id 1 --person-id 1 \
  --gross-cents 3000 --deductions-cents 450
promptbook payroll-runs totals --id 1
promptbook payroll-runs history --id 1
```

## Gift vouchers

Redemptions draw the balance down in the same transaction
that records them. Redeeming past the balance or after
expiry is refused, never clamped.

```bash
promptbook gift-vouchers add --code GV-100 --face-cents 50 \
  --issued-on 2027-01-15 --expires-on 2028-01-15
promptbook gift-vouchers redeem --id 1 --redeemed-on 2027-03-01 \
  --amount-cents 20
promptbook gift-vouchers liability --as-of 2027-03-02
```

## Insurance

A claim can only open against a policy that covered the
incident date, and settlement never exceeds the claim.

```bash
promptbook insurance-policies add --code INS-PL \
  --insurer StageCover --kind public_liability \
  --cover-cents 10000 --starts-on 2027-01-01 --ends-on 2027-12-31
promptbook insurance-claims add --id 1 --claimed-on 2027-06-10 \
  --incident-on 2027-06-01 --amount-cents 250
promptbook insurance-claims settle --id 1 --settled-cents 20000
promptbook insurance-policies expiring --as-of 2027-12-01
```

## Literary submissions

Submissions move received, reading, shortlisted,
commissioned or declined. Shortlisting needs a reader
report; the first report starts the reading flow.

```bash
promptbook submissions add --code SUB-001 \
  --title "The Long Interval" --writer "Jo March" \
  --submitted-on 2027-01-20
promptbook reader-reports add --id 1 --reader "Sam" \
  --reported-on 2027-02-01 --score 82 --recommendation develop
promptbook submissions board
promptbook submissions stale --as-of 2027-06-01
```

## Workshops

Enrolments draw places against capacity; a full or
cancelled workshop refuses new enrolments.

```bash
promptbook workshops add --code WS-VOICE --title "Voice" \
  --session-on 2027-03-15 --starts-at 10:00 --ends-at 13:00 \
  --capacity 20 --fee-cents 25
promptbook enrolments add --id 1 --name "Kim" --places 2
promptbook workshops summary --since 2027-03-01 --until 2027-03-31
```

## Storage, keys, and sponsors

Stored items draw against unit capacity and removal is a
dated status change. Key loans cannot exceed copies held,
and overdue loans report by holder. Sponsor pledges track
money received, and every promised benefit has a delivery
state.

```bash
promptbook storage-units add --code STORE-A --name "Unit A" \
  --capacity-items 100
promptbook stored-items add --id 1 --label "Flats" \
  --quantity 6 --stored-on 2027-04-01
promptbook access-keys add --code KEY-SD --label "Stage door" \
  --copies 2
promptbook key-loans add --id 1 --holder "Sam" \
  --issued-on 2027-03-01 --due-on 2027-03-10
promptbook access-keys overdue --as-of 2027-03-20
promptbook sponsors add --code SP-BANK --name "City Bank" \
  --tier presenting --pledged-cents 5000
promptbook sponsors receive --id 1 --amount-cents 200000
promptbook sponsor-benefits add --id 1 \
  --benefit "Programme credit" --due-on 2027-03-01
promptbook sponsors benefits-due --as-of 2027-03-02
```

Company analytics live under `promptbook analytics`:
`audition-funnel`, `payroll-trend`, `voucher-breakage`,
`insurance-exposure`, `literary-pipeline`, `workshop-fill`,
`storage-pressure`, `key-risk`, and `sponsor-pipeline`.


## Vehicles

Company vans, trucks, and minibuses cannot be
double-booked, and a booking cannot run past the
vehicle's insurance or inspection expiry. Returns record
the odometer, which can never go backwards.

```bash
promptbook vehicles add --code VAN-1 --label "Props van" \
  --seats 3 --insured-until 2027-12-31
promptbook vehicle-bookings add --id 1 \
  --starts-on 2027-05-01 --ends-on 2027-05-02 \
  --driver "Sam" --odometer-start 10000
promptbook vehicle-bookings status --id 1 --status out
promptbook vehicles out --as-of 2027-05-04
promptbook vehicle-bookings status --id 1 \
  --status returned --odometer-end 10420
promptbook vehicles utilisation \
  --since 2027-05-01 --until 2027-05-31
promptbook vehicles cover-expiring --as-of 2027-12-01
```

## Media assets

Archive photos, recordings, and artwork carry usage
rights. Recording a use after the rights lapse, or for a
retired asset, is refused.

```bash
promptbook media-assets add --code IMG-001 \
  --title "Opening night still" \
  --captured-on 2027-03-01 --rights-until 2027-12-31
promptbook media-assets status --id 1 --status cleared
promptbook media-usages add --id 1 --channel web \
  --used-on 2027-06-01
promptbook media-assets rights-expiring --as-of 2027-12-01
promptbook media-assets usage-by-channel \
  --since 2027-06-01 --until 2027-06-30
```
