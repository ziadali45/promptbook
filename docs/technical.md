# Technical and stage management

Cue numbers are unique per kind within a production, so
LX 12 and SQ 12 coexist while a second LX 12 is refused
until the first is cut. The cue sheet lists live cues in
kind and number order for the prompt copy.

```bash
promptbook set-pieces add --id 1 --code SET-WALL --name Wall
promptbook cues add --id 1 --kind LX --number 12 \
  --description "House to half"
promptbook cues sheet --id 1
promptbook show-reports add --id 1 --reported-by Sam \
  --house-count 180 --started-at 19:30 --ended-at 21:45
```

Equipment that fails a safety check leaves service in
the same transaction and returns only when a later check
passes it. The overdue report uses each item's latest
check. Consumable stock moves by signed delta and never
below zero; items at reorder level surface in low stock.
A risk assessment cannot be approved without recorded
controls, and approved scores of twelve or more are
listed as high risks.

```bash
promptbook equipment add --code EQ-LX1 --name Lantern \
  --category lighting
promptbook safety-checks record --id 1 \
  --checked-on 2027-01-01 --next-due-on 2027-07-01 \
  --result pass
promptbook equipment overdue-checks --as-of 2027-07-11
promptbook consumables add --code CONS-TAPE \
  --name "Gaffa tape" --stock 3 --reorder-level 2
promptbook consumables adjust --id 1 --delta -1
promptbook consumables low-stock
promptbook risk-assessments add --assessed-on 2027-03-01 \
  --activity "Flying scenery" --hazard "Falling flat" \
  --likelihood 3 --impact 5 \
  --controls "Secondary safety bonds"
promptbook risk-assessments high
```
