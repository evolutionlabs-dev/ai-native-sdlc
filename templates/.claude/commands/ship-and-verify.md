---
description: Ship a committed change and prove where it got to. Gates green first, conflict check, never push over a running verdict, a cheap watcher instead of hand-polling, first runs done right, and MERGED, SHIPPED and DONE kept apart.
---

# /ship-and-verify

The mechanized ship loop. Run it when work is committed and you mean to push,
instead of improvising the wait. It ends with an honest state: MERGED,
SHIPPED or DONE.

`.claude/commands/` is where Claude Code looks for commands. Any other agent
tool can use this file the same way: paste it as the prompt.

It exists because sessions burn time hand-polling CI while the real blocker is
a merge conflict a local check finds in seconds, and because "it merged" keeps
getting reported as "it works".

## 1. Green before you push (contract)

The coordinator pushes when these are green on a quiet tree (no other verdict
in flight, no sibling mid-edit):

```bash
{{PREFLIGHT_CMD}}; echo "exit=$?"
{{TEST_RUNNER}} {{META_TEST_PATH}}; echo "exit=$?"
{{COVERAGE_RATCHET_CMD}}; echo "exit=$?"
```

- Red is not green. Cannot-measure is not green.
- `/manager-pre-push-review` is answered in writing.
- A stop class (customer-facing sends, money, secrets, deletions or history
  rewrites, public surfaces) waits for the human's yes for this push. A
  standing "hold" stops every push.

**Local gates lie both ways** (contract). A red is often the environment: a
missing package, a different interpreter, or two suites starving each other of
memory. A green misses what selection from the diff cannot see: a deleted file
leaves no path to select tests by, a workflow can name a secret, a tag can hide
inside data. Check those three by hand when your diff has them.

## 2. Conflict check (contract)

```bash
{{SHIP_VERIFY_SCRIPT}}
```

- **CLEAN** → step 3.
- **CONFLICT** → `git merge origin/{{DEFAULT_BRANCH}}`, resolve the named
  files, re-run until clean. Never push into a known conflict: auto-merge
  stalls on it and you find out the slow way.

## 3. Never push to a branch whose CI is running (binding)

A second push cancels the verdict in flight. A coordinator once pushed onto a
running check, and the verdict it was waiting for never came. Look first, with
your CI provider's tool, for example:

```bash
gh run list --branch "$(git rev-parse --abbrev-ref HEAD)" --status in_progress --limit 5
```

If a run is in progress: hold, say so in your status line, and push when it
finishes.

## 4. Push

```bash
git push -u origin "$(git rev-parse --abbrev-ref HEAD)"
```

Required gates run, then auto-merge (if configured) lands the branch.

## 5. Watch cheaply; do not hand-poll (binding)

Arm one watcher and wait inside it:

```bash
until git fetch origin {{DEFAULT_BRANCH}} -q && git merge-base --is-ancestor HEAD origin/{{DEFAULT_BRANCH}}; do sleep 60; done
```

Or read a committed workflow-liveness snapshot, or fetch only the failed jobs'
logs if you suspect a failure. Full run-list payloads are large; never poll
with them.

**All gates green and the commit still not on `{{DEFAULT_BRANCH}}` means a
merge conflict is blocking auto-merge** (contract). Stop waiting; go back to
step 2.

**Know your propagation clock.** Write down, for your project, how long
push to merge takes and how long merge to live takes. No live probes before
the window has passed.

## 6. First runs (contract)

- **Dispatch the first run of a NEW scheduled job** right after it merges,
  once you have read it and confirmed a run is safe (idempotent, no outward
  sends). Code that never ran is not shipped.
- **Never hand-dispatch an EXISTING job that writes the real record** "to see
  if the fix works". Its next scheduled run is the production check. Four hand
  runs of such a job in one day rebuilt a saved day and set off a false
  replay alarm.

## 7. Name the state: MERGED, SHIPPED or DONE (contract)

```bash
git rev-list --count origin/{{DEFAULT_BRANCH}}..HEAD   # 0 = on the default branch
```

- **MERGED:** the count is 0. A fact about your tooling, not your software.
- **SHIPPED:** merged, and you can name the production check whose green you
  observed: the run that executed it, its output, the live artifact.
- **DONE:** shipped, and the failure it prevents has stayed away for a derived
  hold window, `N = clamp(ceil(3 · φ / λ), floor, cap)`. The formula and its
  terms are in the DONE section of `AGENTS.md`. It is a detection test, not a
  certainty test: say so.

Report exactly one of the three per change, and name the check still pending.
"Tests pass" and "auto-merged" are MERGED.
