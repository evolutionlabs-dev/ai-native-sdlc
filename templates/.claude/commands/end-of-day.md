---
description: Session-close ritual — validate, sweep rot, confirm shipped, report honest status. Run before you end any work session (the bookend to /morning).
---

You are the active session wrapping up. This is the end-of-day / end-of-work
ritual, invoked as `/end-of-day` — the session-close bookend, symmetric with `/morning`.
It is the heavier superset of pre-commit hygiene. Run it before you consider ANY work
session finished, regardless of which part of the codebase you were in. Execute in order,
**act on what each step names**, and report in plain prose — no preamble, no questions.

## Step 1 — Validate before you push (the gate you own)
If you changed any **structural** surface — a shared manifest, a CI workflow, a test
config, a shared interface contract, a top-level project-instructions file — run the
fast structural checks **locally before pushing**. CI will run the full gate anyway;
running the cheap subset first saves a wasted cycle:
```bash
{{TEST_RUNNER}} {{META_TEST_PATH}}     # fast, dependency-light structural checks
```
> The cost of skipping this is always the same shape: a session changes a count or a
> claim in one doc, forgets a sibling doc that asserts the same count, and the merge
> gate — not this local check — is what catches it, several minutes later than it had to.

If you added/removed a structural unit (a module, a client, a workflow), also confirm
any place that hand-states a count of those units is in sync — a metric written in prose
rots silently because nothing gates it.

## Step 2 — Memory surface closed
- Every bug you found → an issue filed (a memory cell future sessions will search).
- Work recorded on its anchoring issue via a comment — **never** by overwriting the
  issue body (silently destructive and easy to do by accident with a generic "update"
  call).
- If your project has a coverage/attachment-point index of some kind: for each
  new/changed file, confirm it is indexed, index any the map misses, and bump that
  entry's "last verified" marker to today.

## Step 3 — Rot swept (one command, then act)
```bash
{{ROT_SCAN_CMD}}     # superset: structural integrity · dead links · stale headers · stale index entries · open time-boxed items
```
Fallback if unavailable: run structural-integrity, dead-link, and stale-header checks
individually. Act on what they name — an expired observation window or time-boxed
commitment must be **closed, extended, or explicitly accepted** (never left dangling);
a stale index entry outside your area gets **surfaced, not silently bumped**.
- **Ratchet:** if a rot-tracking baseline shows a class you grew this session, shrink it
  back before closing — a baseline is never hand-raised to make a red run green.
- Issues you filed/edited carry consistent labels for area, priority and type, using
  whatever your project's canonical label taxonomy is.
> If your VCS clone is shallow (a partial history checkout), docs older than the shallow
> boundary should be **skipped, not false-flagged** by any freshness check. Deepen the
> clone only if you need full history coverage.

## Step 4 — Kitchen clean
```bash
git status                                  # empty
git rev-list --count origin/{{DEFAULT_BRANCH}}..HEAD      # 0 if merged; else state plainly why not
```
No untracked files dangling. Branch pushed and confirmed (`git log origin/<branch>..HEAD`).
Do **NOT** delete or flag merged branches as a general habit — many teams retain them
deliberately as a record of work; check your project's own branch-retention policy before
proposing cleanup. Only *unmerged*, at-risk work is a branch problem worth raising.

## Step 5 — Status honest (SHIPPED ≠ MERGED ≠ DONE)
For each change, say which it is and name the production check still pending:
- **MERGED** = on the default branch. A version-control event, not a quality signal.
- **SHIPPED** = the integration ran in production — name the artifact/log that proves it.
- **DONE** = SHIPPED + a held observation window at an acceptable defect/error rate,
  with whatever tool your project uses as referee for that hold.

"Tests pass / auto-merged" is MERGED, not SHIPPED. A change awaiting its first live run is not
verified — say so, and name the run that will verify it.

## Step 6 — Report
Plain prose: what ran, what it said, what you did, what's still pending and who owns it.
Surface only the decisions that actually need a human. Don't ask for a plan; don't hand
back a wait you can poll yourself.
