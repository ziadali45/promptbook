# Touring

A tour belongs to a production and visits stops in date
order; stops cannot overlap. Each stop may name a venue,
a guarantee, and a box-office split in basis points.

```bash
promptbook tours add --id 1 --code TOUR-SPRING \
  --name "Spring tour" --starts-on 2027-04-01
promptbook stops add --id 1 --city Leeds \
  --arrives-on 2027-04-02 --departs-on 2027-04-04 \
  --guarantee-cents 2000.00 --split-bp 7000 \
  --box-office-cents 4000.00
promptbook tours settlement --id 1
```

Settlement owes the greater of the guarantee and the
split share of the recorded box office, with both
figures shown for checking against the venue statement.

## Logistics

```bash
promptbook travel add --id 1 --from-place London \
  --to-place Leeds --mode coach --departs-on 2027-04-02 \
  --cost-cents 300.00
promptbook lodging add --id 1 --property Hotel --rooms 2 \
  --checkin-on 2027-04-02 --checkout-on 2027-04-04 \
  --rate-cents 80.00
promptbook perdiems add --id 1 --person-id 2 \
  --starts-on 2027-04-02 --ends-on 2027-04-04 \
  --rate-cents 25.00
promptbook freight add --id 1 --description "Set truck" \
  --cost-cents 500.00
promptbook tours costs --id 1
```

The costs report totals travel, lodging (rooms times
nights times rate), per diems (inclusive days times
rate), and freight, then nets the total against
settlement due. Cancelled and void rows never count.
