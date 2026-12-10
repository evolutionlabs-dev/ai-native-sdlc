---
description: Session-close ritual. Validate, grade what shipped against the merge log, close the memory surface, sweep rot, append never rewrite, leave it clean, archive finished lanes, post the daily digest for the human, and report honest status.
---

# /end-of-day

The session-close routine. Run it before you call ANY work session
finished, whatever part of the codebase you were in. If the done module is
installed, `/morning` is its opening bookend. Execute the steps in order, act
on what each one names, and report in plain prose: no preamble, no questions.

## Step 1: Validate structural changes locally (contract)

If you changed a structural surface (a shared manifest, a CI workflow, test
config, a shared interface, the project brief), run the tests before
pushing:

```bash
{{TEST_CMD}}; echo "exit=$?"
```

If the quality module is installed, run its fast meta-suite as well.

A session that changes a count in one doc and misses the sibling doc that
states the same count gets caught by the merge gate later than it had to be.
If you added or removed a structural unit, check every place that states a
count of them by hand.

## Step 2: What shipped, graded against the merge log (contract)

Read the log, never your memory:

```bash
git fetch origin {{DEFAULT_BRANCH}} -q; echo "fetch exit=$?"
git log --first-parent --since="[start of today]" --format='%h %ad %s' --date=short origin/{{DEFAULT_BRANCH}}
```

- List every landed change, each with its state: MERGED, SHIPPED or DONE
  (Step 7).
- If the fetch failed, or the clone is too shallow to reach the window, the
  answer is **cannot-measure**, never "nothing shipped" (the receipt is in
  `docs/ai-native-sdlc/receipts.md`).
- If the log and your memory disagree, the log wins. Say what you had missed.

## Step 3: Close the memory surface (contract)

- Every bug you found has an issue.
- Work is recorded on its anchoring issue as a comment, **never** by
  overwriting the issue body.
- If your project keeps an index of its files, each new or changed file is
  in it, and the entry's "last verified" date is today.

## Step 4: Sweep rot, then act (contract)

Run your project's rot sweep, if it has one: integrity, dead links, stale
headers, stale index entries, expired windows. If it has none, say so: the
sweep is cannot-measure, never clear.

- An expired observation window is closed, extended or explicitly accepted,
  never left dangling.
- A stale entry outside your area is surfaced, not silently bumped.
- **Ratchet:** shrink any rot class you grew this session, or name why it
  grew. Never raise a baseline to turn red green.
- In a shallow clone, docs older than the boundary are reported as skipped
  (the check does not apply there), never counted as clear.

## Step 5: Append, never rewrite (invariant)

A repair by rewrite destroys the evidence the next stateless worker needs.

- No `--amend` on pushed work, no force-push, no issue-body overwrite.
- A bad record is restored by a new commit that appends the good state.
- A missing citation or trailer goes in a backfill ledger, not an amended
  commit.
- Old branches are renamed, never deleted. Only unmerged work at risk is a
  branch problem worth raising.

## Step 6: Leave it clean, archive lanes (contract)

```bash
git status --short                  # empty
git rev-list --count @{u}..HEAD     # 0 = every commit is pushed; else say why not
```

- No untracked files left dangling. Your branch is pushed, or you say why not.
- **Archive every finished lane.** With more than twenty lanes live,
  coordinating them costs more than their work. A lane still running gets a
  named row in your report: owner, paths, what it is waiting on.
- If you are the coordinator: is your successor named, and has your context
  compacted today? If it has, re-read the record before any push tomorrow; if
  the succession module is installed, `/succession` comes first.

## Step 7: Honest status, MERGED, SHIPPED or DONE (contract)

For each change, say which, and name the check still pending:

- **MERGED:** on `{{DEFAULT_BRANCH}}`. A version-control event, not a quality
  signal.
- **SHIPPED:** it ran in production. Name the run or artifact that proves it.
- **DONE:** if the done module is installed, shipped and held quiet for its
  hold window (see `docs/ai-native-sdlc/modules/done.md`). Never a number
  picked by feel. Without the module, report MERGED or SHIPPED only.

"Tests pass" and "auto-merged" are MERGED. A change awaiting its first live run
is not verified: name the run that will verify it.

## Step 8: Post the digest for the human (coordinator; contract)

The human does not read every commit. They see the stop-class pushes, which
waited for their yes, and this daily digest of everything else. Run it for
the day:

```bash
python3 .sdlc/digest.py --since <yesterday's ref>; echo "exit=$?"
```

- Run it from the repository root. The installer put it there; it needs
  nothing but Python.
- `<yesterday's ref>` is the last commit the previous digest covered. Write
  it at the foot of each digest so the next one can start there.
- It lists what landed on `{{DEFAULT_BRANCH}}`, one line per commit. At the
  top, "Needs you": any commit with a `Stop-Class:` trailer, or touching a
  path in `.sdlc/stop-paths`, and no `Approved-by:`. Then "Approved", then
  "Landed (not re-verified here)": the digest never re-runs a gate, so it
  never calls anything green.
- Exit 0 is clear, 1 means something needs the human, 2 is cannot-measure.
  On 2, say so and post Step 2's log instead. Never post an empty digest as
  "nothing landed".
- Post it where the human reads, **stop-class items first**. Without the
  kit, write the same shape by hand from Step 2's log.
- Whether a digest is enough review for your team is unmeasured. Say so if
  asked.

## Step 9: Report

Plain prose: what shipped (from Step 2), what ran, what it said, what you did,
what is still pending and who owns it. Surface only the decisions that need a
human. Never hand back a wait you can poll yourself.
