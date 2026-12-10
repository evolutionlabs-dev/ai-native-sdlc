--- description: Daily operational check. Sync, grade what shipped against the
merge log, audit the quality gates and DONE holds, patrol workflow, deploy and
artifact health, archive finished lanes, work the queue, and name one target.
---

# /morning

The daily operational check, and the opening bookend to `/end-of-day`. Run it
at the start of each working day, before new work. Execute the steps in order
and report in plain prose: no preamble, no questions, just findings.

## Step 0: Sync, and re-certify if you compacted (contract)

```bash
git fetch origin {{DEFAULT_BRANCH}} && git merge origin/{{DEFAULT_BRANCH}}
```

Work on a `{{BRANCH_PREFIX}}/*` branch; create one if needed. If you are the
coordinator and your context compacted since you last worked, re-read the
record before any push or send; if the succession module is installed, run
`/succession` re-certification first. Your summary of yesterday is carried,
not checked.

## Step 1: What shipped, graded against the merge log (contract)

```bash
git log --first-parent --since="24 hours ago" --format='%h %ad %s' --date=short origin/{{DEFAULT_BRANCH}}
```

List each landed change with its state (MERGED, SHIPPED or DONE). If the fetch
failed or the clone cannot reach the window, say **cannot-measure**, never
"nothing shipped" (the receipt is in `docs/ai-native-sdlc/receipts.md`).

## Step 2: Orient (contract)

Load only the parts of the project brief and your tooling that cover today's
patrol: quality audits, status and operations snapshots, and the open-work
queue. Nothing else enters context.

## Step 3: Audit the gates and DONE holds (contract)

Run your project's standing audits, in parallel where you can. Same checks
every day:

```bash
{{DONE_TRACKER_CMD}}
```

- **The critical-defect gauge.** Check it held its floor over the last few
  days, and name any new defect class.
- **DONE holds.** Each class's hold window is derived, never picked by feel
  (see `docs/ai-native-sdlc/modules/done.md`). Flag any class that crossed its
  window and any that backslid. A class at the cap reads "extended watch".
- **Alerts.** Diff today's alerts against the newest frozen baseline, found
  by lookup, never a hard-coded date. A hard-coded date one day points at a
  stale file and reports a wall of fake regressions.
- **Observation windows.** List those expired and those due within 7 days.
  An expired window is the first thing the day addresses.

## Step 4: Ops rails: workflow liveness (contract)

Read the committed snapshot at `{{WORKFLOW_LIVENESS_PATH}}`; production
refreshes it. List every workflow whose status is not OK, with its reason.
Then act during the patrol:

- **Triage first.** An alarm that is always red is never read. Sort the
  failures by cause before fixing any: most "broken" jobs in one triage were
  a full disk, and only one was a real bug.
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
- **Artifact freshness.** Run your freshness check read-only (the patrol
  reads; production owns the state). Name every stale artifact with its age
  against its contract. An artifact you could not check is cannot-measure,
  never fresh. A new producer ships with its freshness contract in the same
  commit.

## Step 6: Lanes and the work queue (contract)

- **Archive finished lanes** from yesterday. Re-brief or archive any lane
  with no owner. With more than twenty live, coordination cost dominates.
- **The queue:** `{{QUEUE_BOARD_CMD}}`. Name every `priority/now` item, every
  item waiting on a human, and the open, claimed and cleared counts. Drain
  any small, safe item now.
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
   and cannot-measure artifacts.
7. **Lanes and queue.** Lanes archived; `priority/now` and human-decision
   items; what was drained; counts.
8. **Acceptance walk.** Fresh or stale; findings by surface.
9. **Today's highest-leverage target.** One specific action.

Do not propose a plan or ask for direction. Report, name the target, and let
the human pick.
