---
description: Daily operational check. Sync, grade what shipped against the merge log, audit the quality gates and DONE holds, patrol workflow, deploy and artifact health, archive finished lanes, work the queue, and name one target.
---

# /morning

The daily operational check, and the opening bookend to `/end-of-day`. Run it
at the start of each working day, before new work. Execute the steps in order
and report in plain prose: no preamble, no questions, just findings.

`.claude/commands/` is where Claude Code looks for commands. Any other agent
tool can use this file the same way: paste it as the prompt.

## Step 0: Sync, and re-certify if you compacted (contract)

```bash
git fetch origin {{DEFAULT_BRANCH}} && git merge origin/{{DEFAULT_BRANCH}}
```

Work on a `{{BRANCH_PREFIX}}/*` branch; create one if needed. If you hold a
coordinator seat and your context compacted since you last worked, run
`/succession` re-certification before any push or send. Your summary of
yesterday is carried, not checked.

## Step 1: What shipped, graded against the merge log (contract)

```bash
git log --first-parent --since="24 hours ago" --format='%h %ad %s' --date=short origin/{{DEFAULT_BRANCH}}
```

List each landed change with its state (MERGED, SHIPPED or DONE). If the fetch
failed or the clone cannot reach the window, say **cannot-measure**, never
"nothing shipped". A daily summary once reported nothing on a day with more
than twenty merges, because its reader could not see the merge log.

## Step 2: Orient (binding)

Load only the part of the project brief that covers today's patrol: your
quality-audit, status and operations tooling, and the open-work queue.

```bash
{{METRICS_MODULE}} orient
```

## Step 3: Audit the gates and DONE holds (contract)

Run your project's standing audits, in parallel where you can. Same checks
every day; the names are yours:

```bash
{{METRICS_MODULE}} baseline-defects --since [N days ago]
{{METRICS_MODULE}} done-tracker
{{METRICS_MODULE}} alerts --diff LATEST
{{METRICS_MODULE}} obs-window expired
```

- **DONE holds** use the derived window, `N = clamp(ceil(3 · φ / λ), floor,
  cap)`, from the DONE section of `AGENTS.md`. Flag any class that crossed
  its window and any that backslid. A class at the cap reads "extended watch".
- **Alerts** diff against the newest frozen baseline (`LATEST`), never a
  hard-coded date, which will one day point at a stale file and report a wall
  of fake regressions.
- **An expired observation window** is the first thing the day addresses.

## Step 4: Ops rails: workflow liveness (contract)

Read the committed snapshot at `{{WORKFLOW_LIVENESS_PATH}}`; production
refreshes it. List every workflow whose status is not OK, with its reason.
Then act during the patrol:

- **Triage first.** An alarm that is always red is never read. Sort the
  failures by cause before fixing any. In one triage of sixteen "broken"
  workflows, twelve were out of disk and one was a real bug.
- **Runner death** (died mid-step, stuck step, log download fails) → re-run the
  failed jobs once. A second failure is real: diagnose it.
- **A NEW workflow that has never run** → read it, confirm a run is safe
  (idempotent, no outward sends), and dispatch it once. If it is not safe,
  hand it to a human as a paste-ready dispatch.
- **Never hand-dispatch an EXISTING job that writes the real record** to test
  a fix. Its scheduled run is the production check.
- **Anything else** → read the failure logs and find the root cause first.
  The alarm often points at the wrong layer, and a fix may be merged but not
  yet run.

## Step 5: Deploy and artifact freshness (contract)

- **Deploy health.** Read `{{DEPLOY_HEALTH_PATH}}`: is live serving what
  `{{DEFAULT_BRANCH}}` built? Before calling it behind, compare when live was
  observed against when the expectation was generated. A gap between two
  clocks is not a broken deploy. Say which you are looking at.
- **Artifact freshness.** `{{METRICS_MODULE}} artifact-freshness --dry-run`
  (the patrol reads; production owns the state). Name every stale artifact
  with its age against its contract. Unknown means "I could not look", never
  fresh. A new producer ships with its freshness contract in the same commit.

## Step 6: Lanes and the work queue (contract)

- **Archive finished lanes** from yesterday. Re-brief or archive any lane
  with no owner. With twenty or more live, coordination cost dominates.
- **The queue:** `{{METRICS_MODULE}} queue board`. Name every high-priority
  item, every item waiting on a human, and the open, claimed and cleared
  counts. Drain any small, safe item now.
- **The standing acceptance walk:** read `{{UAT_LATEST_PATH}}`. A walk much
  older than its cadence is itself a finding. Name failing surfaces; do not
  re-file what is already filed.

## Step 7: Append, never rewrite (invariant)

Everything the patrol writes is additive: a comment, never an issue-body
overwrite; a new baseline file, never an edited old one; a new commit, never
an amend. The next stateless reader needs the history intact.

## Step 8: Report

Plain prose. Be specific: name the surface, class or file.

1. **What shipped** in the last 24 hours, by state, from the merge log.
2. **Defects and gates.** Did the critical-defect gauge hold its floor? New
   or cleared alerts, and the net direction.
3. **DONE holds.** Classes that crossed their window; any backsliding.
4. **Observation windows.** Expired, and due within 7 days.
5. **Ops rails.** Broken or stale workflows, what the patrol did about each,
   and what is still red.
6. **Deploy and freshness.** Live versus built, real lag or two clocks; stale
   and unknown artifacts.
7. **Lanes and queue.** Lanes archived; high-priority and human-decision
   items; what was drained; counts.
8. **Acceptance walk.** Fresh or stale; findings by surface.
9. **Today's highest-leverage target.** One specific action.

Do not propose a plan or ask for direction. Report, name the target, and let
the human pick.
