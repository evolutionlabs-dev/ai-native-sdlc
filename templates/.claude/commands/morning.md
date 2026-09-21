---
description: Daily operational check — sync, clip on to the relevant area, audit the defect/quality gates, patrol workflow health and open work queues, report.
---

You are the active session. This is the daily operational check ritual,
invoked as `/morning`. Execute the following in order. Report in plain
prose — no preamble, no questions, just the findings.

## Step 0 — Sync
```bash
git fetch origin {{DEFAULT_BRANCH}} && git merge origin/{{DEFAULT_BRANCH}}
```
If the current branch isn't a `{{BRANCH_PREFIX}}/*` branch, create one now.

## Step 1 — Clip on
The patrol spans whatever quality-audit, status-reporting, and operations
tooling your project maintains, plus any queue of open work items assigned to
agents. Load those neighborhoods first. Don't pre-read your whole
project-instructions file cold — read only the part relevant to today's patrol.
```bash
{{METRICS_MODULE}} orient          # or however your project surfaces "what area does this cover"
```

## Step 2 — Audit
Run your project's standing quality-audit commands, in parallel if possible:
```bash
{{METRICS_MODULE}} baseline-defects --since <N days ago>
{{METRICS_MODULE}} weekly-census
{{METRICS_MODULE}} done-tracker
{{METRICS_MODULE}} gate-leak-triage
```
(Substitute your project's actual defect-baseline, census, DONE-hold, and
gate-leak tools — the point is running the same four checks every day, not
these exact names.)

## Step 3 — Regression check against a frozen baseline
```bash
{{METRICS_MODULE}} alerts --diff LATEST
```
Note any new alerts (regressions) and any cleared alerts (progress).
`LATEST` should auto-pick the newest frozen baseline file — a hardcoded date
here will eventually point the patrol at a stale baseline and report a wall of
fake regressions.

## Step 4 — Temporal axis check
```bash
{{METRICS_MODULE}} obs-window expired
```
If any time-boxed observation window is expired, flag it — that's the first
thing the day should address before other work.

## Step 5 — Ops rails (workflow liveness)
Read a committed watchdog snapshot — do NOT recompute it live if the live
fetch needs outbound network access your environment doesn't have (production
should be the one refreshing this artifact):
```bash
python3 - <<'EOF'
import json
d = json.load(open("{{WORKFLOW_LIVENESS_PATH}}"))
print("counts:", d.get("counts"))
for w in d.get("workflows", []):
    if str(w.get("status", "")).upper() != "OK":
        print(f"- {w['workflow']}: {w['status']} — {w.get('reason', '')}")
EOF
```
For each flagged workflow, act during the patrol, not after it:
- **Broken with a runner-death signature** (died mid-step, step stuck
  in-progress, log download 404s, checkout/install kill) → re-run its failed
  jobs ONCE via your CI provider's rerun API. A second failure is real —
  diagnose it, don't re-run again.
- **Stale because the workflow has never run** → a workflow isn't shipped
  until its first run has actually happened: read the workflow file first
  and confirm a run is safe (idempotent, build-only, no external sends), then
  dispatch it once. If it isn't safe to run unattended, hand it to a human in
  a copy-paste-ready dispatch format instead.
- **Anything else** → pull the failure logs and root-cause before touching
  anything. The alarm is often pointing at the wrong layer — check whether a
  fix is already merged but has simply never run (merged is not shipped).

## Step 5b — Deploy health (does live serve what the default branch built?)
Workflow liveness answers "did the producer run?"; this answers "did the
build reach the customer?" Every merged-not-shipped item on a deployed surface
clears through here, so read it before reporting anything as shipped:
```bash
python3 - <<'EOF'
import json
d = json.load(open("{{DEPLOY_HEALTH_PATH}}"))
v = d["verdict"]
print(f"state: {v['state']} — {v['reason']}")
print("live:", d["live"]["releaseId"], "| observedAt:", d["live"]["observedAt"])
print("expected:", d["expected"]["releaseId"], "| source:", d["expected"]["source"])
print("consecutive deploy failures:", d["runs"]["consecutiveFailures"])
EOF
```
"Behind" is not automatically a fault — compare `live.observedAt` against
`generated_at` first. A drift verdict computed from a live reading hours older
than the expected one is measuring the gap between two clocks, not a broken
deploy. Say which of the two you are looking at.

## Step 5c — Artifact freshness (does the content actually advance?)
The instrument that catches a producer running happily and publishing
nothing new. Ideally this step is **self-expanding**: it reads every contract
in a config file, so a surface added there is patrolled from the next run
without editing this command.
```bash
{{METRICS_MODULE}} artifact-freshness --dry-run
```
`--dry-run` because the patrol reads; production owns the state file. Name
every stale row with its age against its contract, and treat "unknown" as "I
could not look," never as fresh. A brand-new row is a contract that has just
been added — it baselines on first sighting and is watched from the next run.

**When you build a new producer of content, add its freshness contract in the
same commit.** A surface that ships with no contract is a surface that can go
quiet unnoticed.

## Step 6 — Open work queue
```bash
{{METRICS_MODULE}} queue board
```
Name every open high-priority item, every item flagged "needs a human
decision," and the open/claimed/cleared counts. Cross off any item the
Step-5 actions just addressed (a well-built sensor clears its own entry when
the underlying condition heals). If an open item is small, safe, and within
this session's reach, drain it now; otherwise it stays named in the report.

## Step 7 — Standing acceptance-test walk
Read whatever standing agent walks your user-facing (or machine-facing)
surfaces on a schedule:
```bash
python3 - <<'EOF'
import json
d = json.load(open("{{UAT_LATEST_PATH}}"))
print("generatedAt:", d["generatedAt"], "| criteria:", d["criteriaCount"],
      "| requests:", d["requestsMade"], "| personas:", d["personas"])
print("findings:", len(d["findings"]))
for f in d["findings"]:
    print("-", f)
EOF
```
A `generatedAt` much older than the walker's expected cadence is itself a
finding — the walker stopped; check its scheduled runs. Findings should be
auto-filed to your open-work queue; don't double-file, just name them.

## Step 8 — Report

Plain prose, answer each of these. Be specific, name the surface/class/URI:

1. **Content/defect fidelity.** Did your critical-defect gauge stay at its
   floor overnight? If not, which area(s), which defect class(es).
2. **Gate integrity.** Any regression or new-defect-class alert? Cause if
   obvious.
3. **DONE compliance.** Any class crossing its held-quiet threshold? Any
   backsliding on a previously-DONE class?
4. **Baseline alert delta.** How many new alerts since the frozen baseline?
   How many cleared? Net direction.
5. **Observation windows.** Any expired? Anything due within 7 days?
6. **Ops rails.** Any workflow broken or stale? What did the patrol already
   do about each (re-run, first-run dispatch, log diagnosis) and what is
   still red?
7. **Open work queue.** High-priority items by name; human-decision items;
   what got drained this patrol; open/claimed/cleared counts.
8. **Standing acceptance test.** Walker fresh? Findings count; name any
   surface/persona that failed.
9. **Deploy + artifact freshness.** Is live serving what the default branch
   built, or is it behind — and is that a real lag or two clocks? Which
   contracted artifacts are stale, by how much against their contract, and
   which are unknown (unmeasured, not fresh)?
10. **Today's highest-leverage target.** Given the above, what one thing
    would move the needle most — fix a regression, clear a high-impact
    alert, ship a held observation-window decision, or something the audit
    surfaced that's not yet ticketed. One specific action.

Don't propose a plan. Don't ask for direction. Report and name the target.
The human picks.
