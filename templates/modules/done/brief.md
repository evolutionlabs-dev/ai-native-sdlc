# Module: done

**Adds:** three separate claims (MERGED, SHIPPED, DONE), first runs done
right, and a hold before DONE that is derived from data or fixed.

**You need it when:** your changes run in production or on a schedule, and "it
merged" keeps getting reported as "it works".

## SHIPPED Is Not MERGED Is Not DONE

**Layer:** contract

Why: three different claims; blurring them is the commonest over-report.

- **MERGED:** landed on `{{DEFAULT_BRANCH}}`. A fact about tooling.
- **SHIPPED:** it ran for real, with evidence such as a job log or a real
  output. Name the check you observed.
- **DONE:** shipped, and the failure it prevents has stopped, measured in
  production over real time.

Dispatch the first run of a NEW scheduled job right after merging. But
**never hand-dispatch an existing job that writes the real record** to
test a fix; its scheduled run is the production check. A hand run once
rewrote a day of real records and set off a false alarm.

**Green is not moving.** A scheduled job that succeeds has finished; that
does not show that the thing it exists to produce has changed. One job ran
green for months while its own safety check refused every result. For each
scheduled job, compare its last success with the last change to its output,
and explain the ones that have drifted apart: "nothing new to write" and
"could not write" are different answers. If you cannot tell which, the
reading is cannot-measure.

Passing tests is necessary, not sufficient. **The hold is derived, for
teams that measure; otherwise it is a fixed hold of {{DONE_FLOOR}} days.**
For a defect with daily baseline rate `λ` and dispersion `φ` (burstiness;
1 for a steady process), hold for N days:

```
N = clamp(ceil(3 · φ / λ), floor, cap)
```

The `3` is `ln(1/0.05)`, rounded: a still-broken process looks quiet that
long by luck only about 5% of the time. Skipping `φ` understates bursty
failures. `λ = 0` (no baseline measured) is cannot-measure, never an
instant DONE. **The floor** (`{{DONE_FLOOR}}` days) is the shortest hold,
because a quiet day or two proves little; **the cap** (`{{DONE_CAP}}`
days) is the longest, because a rare defect would otherwise hold a change
open for months. Past the cap, call it "extended watch". It is a
detection test, not a certainty test; say so when you report DONE.

Your values, each with one line on why:

- DONE floor: {{DONE_FLOOR}} days, because [why this value].
- DONE cap: {{DONE_CAP}} days, because [why this value].
