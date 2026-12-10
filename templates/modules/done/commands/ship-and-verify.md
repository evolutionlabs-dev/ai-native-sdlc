---
description: Ship a committed change and prove where it got to. Gates green first, conflict check, never push over a running verdict, a bounded watcher instead of hand-polling, first runs done right, and MERGED, SHIPPED and DONE kept apart.
---

# /ship-and-verify

The mechanized ship loop. Run it when work is committed and you mean to push,
instead of improvising the wait. It ends with an honest state: MERGED,
SHIPPED or DONE.

It exists because sessions burn time hand-polling CI while the real blocker is
a merge conflict a local check finds in seconds, and because "it merged" keeps
getting reported as "it works".

## 1. Green before you push (contract)

The coordinator pushes when the gate is green on a quiet tree (no other
verdict in flight, no sibling mid-edit):

```bash
{{TEST_CMD}}; echo "exit=$?"
```

- Red is not green. Cannot-measure is not green.
- If the quality module is installed, its stronger gates (preflight, the
  meta-suite, the coverage ratchet) are green too, and
  `/manager-pre-push-review` is answered in writing.
- A push in one of the five stop classes (see "Build Freely, Push on Green"
  in `AGENTS.md`) waits for the human's yes for this push. A standing "hold"
  stops every push.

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

A second push cancels the verdict in flight, and the verdict you were waiting
for never comes. Look first, with your CI provider's tool, for example:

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

## 5. Watch cheaply, with a deadline; do not hand-poll (binding)

Arm one watcher and wait inside it. It asks your forge whether the pull
request merged, so it works for squash and rebase merges, where your local
commit never appears on `{{DEFAULT_BRANCH}}`. The example uses GitHub's CLI:

```bash
deadline=$(( $(date +%s) + 3600 ))   # set to your push-to-merge clock, plus margin
while :; do
  state=$(gh pr view --json state -q .state 2>/dev/null)
  case "$state" in MERGED|CLOSED) break ;; esac
  [ "$(date +%s)" -ge "$deadline" ] && { state=TIMEOUT; break; }
  sleep 60
done
echo "state=$state"
```

- **MERGED** → step 6.
- **CLOSED** → it will not land. Find out who closed it and why.
- **TIMEOUT** → cannot-measure, never MERGED. Stop waiting. All gates green
  and still open usually means a merge conflict is blocking auto-merge
  (contract): go back to step 2.

To check a suspected failure, fetch only the failed jobs' logs, or read a
committed workflow-liveness snapshot. Full run-list payloads are large; never
poll with them.

**Know your propagation clock.** Write down, for your project, how long push
to merge takes and how long merge to live takes. The first sets the deadline
above. No live probes before the second has passed.

## 6. First runs (contract)

- **Dispatch the first run of a NEW scheduled job** right after it merges,
  once you have read it and confirmed a run is safe (idempotent, no outward
  sends). Code that never ran is not shipped.
- **Never hand-dispatch an EXISTING job that writes the real record** "to see
  if the fix works". Its next scheduled run is the production check. Hand
  runs of such a job have rebuilt a saved day and tripped a false alarm (see
  `docs/ai-native-sdlc/receipts.md`).

## 7. Name the state: MERGED, SHIPPED or DONE (contract)

```bash
gh pr view --json state,mergeCommit -q '.state + " " + (.mergeCommit.oid // "")'
```

- **MERGED:** the pull request's state is MERGED and you can name its merge
  commit on `{{DEFAULT_BRANCH}}`. A fact about your tooling, not your
  software.
- **SHIPPED:** merged, and you can name the production check whose green you
  observed: the run that executed it, its output, the live artifact.
- **DONE:** shipped, and the failure it prevents has stayed away for its
  hold window (see `docs/ai-native-sdlc/modules/done.md`). It is a
  detection test, not a certainty test: say so.

Report exactly one of the three per change, and name the check still pending.
"Tests pass" and "auto-merged" are MERGED.
