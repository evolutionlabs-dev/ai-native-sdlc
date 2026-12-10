# Module: fleet

**Adds:** cost discipline per turn, the express lane, lane rules learned,
canary rollouts, one canonical tool per problem, and hand-offs from sandboxed
agents.

**You need it when:** one coordinator runs more than a few lanes, or lanes run
in sandboxes that cannot reach everything.

## The Turn Is the Bill

**Layer:** capability (re-measure each model generation)

Why: with current models, cost tracks how often a worker returns to the
model and how much context it re-reads, not how much it writes.

- **Wait inside one command:** loop sleep-and-check in one shell call.
- **Report once,** in a fixed shape, numbers first. No news, no message.
- **Read slices, name fields, batch independent calls.**
- **Use the cheapest model that can answer** for that seat's stakes. The
  coordinator runs on the strongest tier: its errors fan out to every lane.
- **Cost is a lens, not a stop.** A spend number is never the target.

## Lanes at Scale

**Layer:** contract

Why: what holds for three lanes breaks at twenty; these rules were learned
at scale.

### The express lane (designed, not yet measured)

**Layer:** contract

Why: finished lanes should not queue one at a time behind the coordinator.

This is the one canonical write-up; other files point here. With every
change through one coordinator, the merge step landed about a batch an hour
and was the bottleneck. The express lane moves the build-and-push work to
lanes and keeps only verification with the coordinator. For the working
detail, see `docs/ai-native-sdlc/running-a-fleet.md`.

1. Lanes run `/lane`'s own-branch variant and push `lane/<name>`.
2. The coordinator verifies: the diff touches only owned paths; pinned gates
   are green at that commit; `git merge-tree` against the coordinator's head
   shows no conflict. Shared generated files are the usual collision.
3. The coordinator pushes the verified merge to its own branch,
   `{{BRANCH_PREFIX}}/lane-<name>`, so the normal required gates land it. It
   never bypasses a gate.
4. **At most three in flight.** The riskiest goes first and alone. Serialize
   only the lanes whose files collide.
5. **Never express:** the five stop classes, plus flag flips, database
   migrations and new public copy. These take the normal path.

**Measure your own canary** before you trust it: count your first five
landings, and stop on the first bad one. The design is sound on paper; your
repository's collision points are not known until you measure them.

### Lane rules learned

**Layer:** contract

Why: each rule below is a lane that once stalled, collided or lost work.

- **Read-only recon is free.** Aim it at what nothing measures yet.
- **Writing lanes get disjoint scopes:** owned files and a do-not-touch
  list.
- **A lane sharing the coordinator's tree never writes git state:** no
  commit, restore, checkout, reset, stash or worktree. It writes files
  and reports. An isolated lane pushes only to its own lane branch.
- **Every lane prompt says what is pre-approved.** A lane stuck on a
  permission prompt stalls silently.
- **Archive finished lanes the turn they land.** With more than twenty
  live, coordination cost dominates.
- **Heavy suites take turns on a lock;** concurrent ones ran out of memory.
- **Pin the lane environment to match CI,** or say the gates are blind.
- **Stop cleanly at a usage cap:** each lane commits to its own branch and
  stops, a script with no model pushes only on green, and a resume is
  scheduled.

## Canary Before Fan-Out

**Layer:** contract

Why: a failure on one instance is cheap; the same failure everywhere at
once is many incidents and lost trust in the next rollout.

Ship to one observable instance that shares the real risk, run it for
real, and spread only after it holds as long as DONE requires (see the done
module). Name the proof in advance and make rollback one step. **Canary your
own refactors too:** a renamed variable once took a public data build down
for about half a day.

## One Source of Truth, One Canonical Tool

**Layer:** contract

Why: a copy fails twice, as a fix that reaches one copy and a copy that
misses what nobody pasted; and agents in a hurry reinvent tools.

- **A new instance of an existing shape is a one-row data change.** If it
  takes more than about ten lines of diff, fix the abstraction first.
- **Check the capability registry before you build** (problem class,
  canonical tool, consumers), and extend what is there. A merge gate
  (`{{CAPABILITY_AUDIT_CMD}}`) fails a build that duplicates a registered
  tool. Register new capabilities in the change that adds them.

## Handoff Discipline for Sandboxed Agents

**Layer:** contract

Why: a sandboxed agent cannot act outside it, so some work ends with a person.

- **Do not chase bugs you cannot reach.** Identical instant replies from
  every URL are the sandbox boundary, not the service.
- **Finish every hand-off:** exact command or link, inputs, one sentence
  of why, steps in order, "irreversible" said where it applies. Dashboard
  steps go one paste-ready line at a time. Never take a secret in chat.
- **Redesign to remove a hand-off** where you can: a committed file can
  replace a setting the agent cannot change.
