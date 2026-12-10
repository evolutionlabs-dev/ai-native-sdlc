---
description: Session-close ritual. Validate, grade what shipped against the merge log, close the memory surface, sweep rot, append never rewrite, archive finished lanes, and report honest status. The bookend to /morning.
---

# /end-of-day

The session-close bookend to `/morning`. Run it before you call ANY work
session finished, whatever part of the codebase you were in. Execute the steps
in order, act on what each one names, and report in plain prose: no preamble,
no questions.

`.claude/commands/` is where Claude Code looks for commands. Any other agent
tool can use this file the same way: paste it as the prompt.

## Step 1: Validate structural changes locally (contract)

If you changed a structural surface (a shared manifest, a CI workflow, test
config, a shared interface, the project brief), run the fast checks before
pushing:

```bash
{{TEST_RUNNER}} {{META_TEST_PATH}}; echo "exit=$?"
```

A session that changes a count in one doc and misses the sibling doc that
states the same count gets caught by the merge gate minutes later than it had
to be. If you added or removed a structural unit, check every place that
states a count of them by hand.

## Step 2: What shipped, graded against the merge log (contract)

Read the log, never your memory:

```bash
git fetch origin {{DEFAULT_BRANCH}} -q; echo "fetch exit=$?"
git log --first-parent --since="[start of today]" --format='%h %ad %s' --date=short origin/{{DEFAULT_BRANCH}}
```

- List every landed change, each with its state: MERGED, SHIPPED or DONE
  (Step 7).
- If the fetch failed, or the clone is too shallow to reach the window, the
  answer is **cannot-measure**, never "nothing shipped".
- If the log and your memory disagree, the log wins. Say what you had missed.

A daily summary once reported "nothing shipped" on a day with more than twenty
merges, because its reader could not see the merge log.

## Step 3: Close the memory surface (contract)

- Every bug you found has an issue.
- Work is recorded on its anchoring issue as a comment, **never** by
  overwriting the issue body.
- Each new or changed file is in your project's index, and the entry's "last
  verified" date is today.

## Step 4: Sweep rot, then act (contract)

```bash
{{ROT_SCAN_CMD}}     # integrity, dead links, stale headers, stale index entries, expired windows
```

- An expired observation window is closed, extended or explicitly accepted,
  never left dangling.
- A stale entry outside your area is surfaced, not silently bumped.
- **Ratchet:** shrink any rot class you grew this session, or name why it
  grew. Never raise a baseline to turn red green.
- In a shallow clone, docs older than the boundary are skipped, not flagged.

## Step 5: Append, never rewrite (invariant)

A repair by rewrite destroys the evidence the next stateless worker needs.

- No `--amend` on pushed work, no force-push, no issue-body overwrite.
- A bad record is restored by a new commit that appends the good state.
- A missing citation or trailer goes in a backfill ledger, not an amended
  commit.
- Old branches are renamed, never deleted. Only unmerged work at risk is a
  branch problem worth raising.

## Step 6: Clean kitchen, archived lanes (contract)

```bash
git status --short                                    # empty
git rev-list --count origin/{{DEFAULT_BRANCH}}..HEAD  # 0 if merged; else say why not
```

- No untracked files left dangling. Your branch is pushed, or you say why not.
- **Archive every finished lane.** With twenty or more live lanes,
  coordinating them cost more than their work. A lane still running gets a
  named row in your report: owner, paths, what it is waiting on.
- If you hold a coordinator seat: is your successor named, and has your
  context compacted today? If it has, `/succession` comes before anything
  else tomorrow.

## Step 7: Honest status, MERGED, SHIPPED or DONE (contract)

For each change, say which, and name the check still pending:

- **MERGED:** on `{{DEFAULT_BRANCH}}`. A version-control event, not a quality
  signal.
- **SHIPPED:** it ran in production. Name the run or artifact that proves it.
- **DONE:** shipped, and held quiet for the derived window
  `N = clamp(ceil(3 · φ / λ), floor, cap)` (see the DONE section of
  `AGENTS.md` for the terms). Never a number picked by feel.

"Tests pass" and "auto-merged" are MERGED. A change awaiting its first live run
is not verified: name the run that will verify it.

## Step 8: Report

Plain prose: what shipped (from Step 2), what ran, what it said, what you did,
what is still pending and who owns it. Surface only the decisions that need a
human. Never hand back a wait you can poll yourself.
