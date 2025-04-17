# Surtitle scripts

A surtitle script belongs to a production and a
language, with numbered cues an operator advances during
the show. Cue numbers are unique within a script.
Marking a script `ready` recounts its live cues and
refuses an empty script, so the count operators trust is
measured rather than typed.

```bash
promptbook surtitle-scripts add --code SUR-FR \
  --production-id 1 --language French \
  --title "Hamlet surtitles" \
  --translator "Claire Traductrice"
promptbook surtitle-cues add --id 1 --cue-number 1 \
  --speaker Hamlet --line-text "To be, or not to be" \
  --starts-at 00:12:00
promptbook surtitle-cues status --id 1 --status checked
promptbook surtitle-scripts status --id 1 --status ready
promptbook surtitle-scripts by-language
promptbook surtitle-cues by-speaker
promptbook analytics surtitle-coverage
```

Archived scripts take no new cues. The coverage report
shows ready scripts, distinct languages, and cue totals
per production.
