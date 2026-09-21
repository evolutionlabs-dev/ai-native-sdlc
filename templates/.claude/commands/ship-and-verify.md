---
description: Ship a change and verify it actually reached the default branch — cheap conflict-detect before push, then confirm SHIPPED (not just MERGED). Run after committing on a working branch instead of hand-polling CI.
---

# /ship-and-verify

The mechanized ship loop. It exists because of a common, expensive failure
shape: a session burns significant time hand-polling CI with heavy API calls
while the real blocker was a **merge conflict** — discoverable in seconds
locally. Run these steps instead of improvising the wait.

## 1. Conflict-check BEFORE you push

```bash
{{SHIP_VERIFY_SCRIPT}}
```

- **CLEAN / OK to push** → go to step 2.
- **CONFLICT** → `git merge origin/{{DEFAULT_BRANCH}}`, resolve the named
  files, re-run the conflict-check until CLEAN. **Never push into a known
  conflict** — an auto-merge workflow will stall on it and you'll discover it
  the slow way.

## 2. Push

```bash
git push -u origin "$(git rev-parse --abbrev-ref HEAD)"
```

Your required CI gates run, then auto-merge (if configured) lands the branch
on `{{DEFAULT_BRANCH}}`.

## 3. Don't hand-poll CI

A working branch typically auto-merges once its required gates pass (minutes,
not seconds). To watch for the merge, use a **cheap** signal, not repeated
heavy API calls:

- a background git poll: `until git fetch origin {{DEFAULT_BRANCH}} -q && git merge-base --is-ancestor HEAD origin/{{DEFAULT_BRANCH}}; do sleep 60; done` (one notification when it lands), or
- read a committed workflow-liveness snapshot if your project has one (no API
  calls needed), or
- one targeted failed-jobs-only log fetch if you suspect a failure.

Full CI-run-list payloads can be huge — never poll with them repeatedly.

## 4. The diagnosis you must not forget

**All required gates green + commits still NOT on the default branch = a
merge conflict is blocking auto-merge.** Stop waiting. Go to step 1's
conflict-check, resolve, re-push. This is a well-known trap — encode it here
so no session re-derives it the hard way.

## 4b. Know your propagation clock

Measure and write down, for your own project: push → merge takes roughly how
long (gate runtime + auto-merge), and merge → live takes roughly how long
(build + deploy + cache purge, if you deploy anything). Once you know both
numbers: no live probes before the full window has elapsed, and no
self-pinging inside the window — arm ONE cheap watcher (step 3) and one timer
for the deploy tail.

## 5. Confirm SHIPPED, not just MERGED

```bash
git rev-list --count origin/{{DEFAULT_BRANCH}}..HEAD   # 0 = on the default branch
```

SHIPPED requires **both**: count == 0 **AND** you can name the production
check whose green you observed (the gate that ran, the workflow output, the
live artifact). Until then it is MERGED-to-branch — say so honestly. SHIPPED
is not the same claim as MERGED, and neither is the same claim as DONE (a
change holding steady in production over time) — keep the three separate in
every report.
