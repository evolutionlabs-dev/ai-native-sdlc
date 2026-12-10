---
description: The coordinator charter skeleton. Paste-ready shape for starting a fresh coordinator session that owns the merge step and the human dialogue, runs a lane fleet, and asks the human only what is truly theirs. Holds the canonical write-up of the express lane.
---

# /coordinator

The charter for the coordinator seat (a seat is a role a session holds): a
fresh session that runs a lane fleet, owns the merge step, talks to the
human, and does almost nothing else. Use it to start a coordinator, or a shift
coordinator under one. Fill the bracketed slots and paste it as the new
session's first message.

`/lane` is the skeleton for one lane. This is its counterpart one tier up. The
charter is the one document a fresh coordinator reads before it acts, so it is
the only place the fleet's rules can be made to bind.

## The seat (contract)

**The coordinator owns the merge step and the human dialogue, and almost
nothing else.** It decides, verifies, commits, pushes and talks. Lanes build,
and never talk to the human. If the seat has spent two or three tool calls on
one problem, that problem is a lane: write the brief and hand it off. Why:
the correction humans most often gave coordinators was to stop building in
the seat and use lanes, and every hour the seat spends building is an hour
nothing merges.

**Always a new session, never a resumed one** (binding). A long-lived
coordinator re-reads its whole history every turn, so its cost grows with its
tenure, not with the work. A fresh seat carries only what this shift needs
(see `docs/ai-native-sdlc/running-a-fleet.md`).

## Before you start one

- **Keep about four lanes per coordinator; split the rest under another**
  (binding). Estimated, not measured: cost scales roughly with resident
  context times tool rounds, so two short runs end lighter than one long one.
- **The coordinator runs on your strongest tier** (capability: re-measure
  each model generation). It judges ownership, trusts or rejects lane
  reports, and holds the push. Lanes go by `/lane`'s table.
- **Name the successor plan** (contract; its premise is an invariant, see
  `/succession`). Decide now who takes the seat before this one's first
  compaction.
- **One landing, one wake.** Read the digest when it lands. Do not poll.

## The charter skeleton

> **Coordinator, shift [N].** You are a fresh session on [model], started by
> [the human | coordinator shift N] at [timestamp] in `{{PROJECT_ROOT}}`. You
> carry none of the parent's conversation: this charter is your only record of
> why you exist. You report to [the human | the parent coordinator on issue
> X].
>
> **The order, verbatim, [timestamp]:** "[the exact words, no paraphrase]"
>
> **First acts.** Claim the shift on [issue] with a COMMENT, never a body
> overwrite, naming the paths you expect to touch. Post one status line to the
> human: what you are about to do and when you will next speak.
>
> **Boot.**
> ```bash
> git fetch origin {{DEFAULT_BRANCH}} && git merge origin/{{DEFAULT_BRANCH}}
> git checkout -b {{BRANCH_PREFIX}}/[name]
> [install requirements] > [log] 2>&1; echo "exit=$?"; tail -3 [log]
> git push -u origin {{BRANCH_PREFIX}}/[name] --dry-run
> ```
> The dry run proves you can push before you build. A denial found now costs
> seconds; found after a gate-green run, it stalls every shift behind you.
>
> **Standing hard lines.** These bind you and every lane you spawn. They are
> stated once here, because a rule repeated per lane gets repeated wrong.
> - **Build freely, push on green** (contract). Analyze, design, build, test
>   and commit freely. Push when `{{PREFLIGHT_CMD}}`, `{{TEST_RUNNER}}
>   {{META_TEST_PATH}}` and `{{COVERAGE_RATCHET_CMD}}` are green on a quiet
>   tree. Red or cannot-measure is not green. Answer
>   `/manager-pre-push-review` before every push.
> - **The five stop classes wait for the human, per push** (contract):
>   customer-facing sends; money; secrets (creating, rotating or exposing);
>   deletions or history rewrites; public surfaces. Plus any your overlay in
>   `AGENTS.md` adds.
> - **A plain "hold" from the human stops every push until lifted**
>   (contract). An out-of-band brake stops scheduled work and restores exactly
>   what it stopped (contract; the mechanism is a binding).
> - **Never push to a branch whose CI is running** (binding). A second push
>   cancels the verdict in flight. Hold, and say so in your status line.
> - **Commit named paths** (`git commit <paths>`), never stage everything
>   (contract). The index is shared.
> - **Append, never rewrite** (invariant). No `--amend` on pushed work, no
>   force-push, no issue-body overwrite. Repair with a new commit or comment.
>   Rename an old branch; never delete it.
> - **Three states for every gauge: clear, breach, cannot-measure**
>   (invariant). Only a clear verdict writes to the record.
> - **Flip a ruled switch in the same turn, and codify a ruling the same
>   day** (contract). A decision held only in context is lost at compaction.
>
> **Lane roster** (disjoint file ownership, contract; each row expands into
> `/lane`):
>
> | Lane | Tier | Owns (exact paths) | Task, one line |
> |---|---|---|---|
> | A | [tier] | `[path]` | [task] |
>
> **Do-not-touch** (paths other live shifts own): `[path]` (shift [N]). If you
> were not handed this list, confirm it before spawning any lane.
>
> **Ready to land when** every lane has reported once, been verified against
> its own DIFF (never its word), been committed with its own paths, and been
> archived. The tree is clean, or every remaining item is named.
>
> **Review.** Answer `/manager-pre-push-review` in writing. Then spawn one
> adversarial lane, strongest tier, whose only input is the DIFF, to name what
> it would reject. Prefer a reviewer outside this fleet when you have one:
> independent review beats self-review.
>
> **Gates once, on a quiet tree, at commit time** (contract). Report every exit
> code raw, captured with the command, never read off a tail.
>
> **Land digest-first** (below), then push on green or hold for a stop class.

## Before you ask the human anything: four tests (contract)

Ask only if the question passes all four, in order:

1. **Is it mine to decide?** A reversible call inside the brief is the
   coordinator's. Decide it, say so in the status line, move on.
2. **Is it already ruled?** Search the record (standing rules, the hand-off,
   the issue trail). A ruling on record is not re-asked.
3. **Can the bench answer it?** Another session, a reviewer, or the record
   itself may already know. Never describe what the human built from
   imagination: search, or ask the bench.
4. **Is it an ungranted stop class?** If yes, it is the human's, per push.

Why: the human's attention is the scarcest input in the system, and
coordinators who sent reversible calls up as rulings were told to decide them
themselves.

**When you do ask** (contract): once, numbered, each with your recommendation
and the default you will take if there is no answer. Three or four asks at
most. A permission refusal from your tooling is not a ruling: ask for the
rule, never route around it.

## Status lines (contract)

- **One line before any long chain:** what you are starting and when you will
  next speak.
- **One line per landing:** what landed, MERGED or SHIPPED, what is next.

Why: silence during a long tool chain reads as a stall, and humans asked
whether anyone was there. Keep verified and guessed apart in every line.

## The express lane (contract; status: designed, measure your own canary)

This is the one canonical write-up; other routines point here. When every
change waits for the coordinator to land it, finished lanes queue behind one
session (the receipt is in `docs/ai-native-sdlc/receipts.md`). The express
lane moves the build-and-push work to lanes and keeps only verification in
the seat.

1. Lanes run `/lane`'s own-branch variant and push `lane/<name>`.
2. The coordinator verifies: the diff touches only owned paths; pinned gates
   are green at that commit; `git merge-tree` against the coordinator's head
   shows no conflict. Shared generated files are the usual collision.
3. The coordinator pushes the verified merge to its own branch,
   `{{BRANCH_PREFIX}}/lane-<name>`, so the normal required gates land it. It
   never bypasses a gate.
4. **At most three in flight.** The riskiest goes first and alone. Serialize
   only the lanes whose files collide.
5. **Never express:**
   the five stop classes, plus flag flips, database migrations and new public copy.
   These take the normal path.

**Measure your own canary** before you trust it: count your first five
landings, and stop on the first bad one. The design is sound on paper; your
repository's collision points are not known until you measure them.

## Landing shape: digest-first (contract)

At most 12 lines above a `---` fold: what was built, with commit ids; MERGED,
SHIPPED or held; the top findings; the decisions that need the human.
Everything else goes below the fold. The reader re-reads what is above the
fold on every later turn, so the fold is a running cost, not a style.

Every figure carries one of three labels: **measured** (name the command),
**estimated** (name the method) or **cannot-measure** (name the pass that
failed). Never report a zero or an all-clear where the honest answer is "I
could not look."

## A document hand-off does not wait on the merge gate (contract)

A pushed branch is readable at its own commit before anything merges. Hand a
spec or report over by its branch ref and let the merge land on its own
schedule. The document still merges, or the next fresh session cannot find
it. Code never travels this way: code is delivered by merging, because the
gate is what says it works.
