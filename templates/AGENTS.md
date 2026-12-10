# AGENTS.md: {{PROJECT_NAME}}

## Read This First

This is the standing brief every AI agent reads before it touches this
repository. An agent has no memory between sessions. It can also lose
the thread inside one session when its context is compacted, without
noticing, and carry on confidently. So it knows only what is written
down: this file, plus the issues, labels, pull requests and commit
history. Read it as notes for a capable new hire who forgets everything
at the end of the shift, and sometimes in the middle.

> **How to read this file.** Every rule has a **Layer:** line under its heading.
> Each rule gives a one-line why; new rules also give the incident that taught them.
> - **invariant**: true of any fleet of stateless AI workers, because AI forgets, keeps moving forward, and can confabulate. It changes only on evidence that AI itself changed.
> - **contract**: what your team must provide, whatever its tools.
> - **binding**: today's tool. Swap it freely; keep the contract it serves.
> - **capability (re-measure each model generation)**: an assumption about current models. Check it again when the model changes.

This file is vendor-neutral. The routines sit in `.claude/commands/`
because one tool reads that path; any tool can use them as prompts.

## Keep This File on a Diet

**Layer:** contract

Why: every agent and sub-agent re-reads this file on every turn, so its
size is a standing cost multiplied by the fleet.

A rule belongs here only if it applies to nearly every task and breaking
it causes real rework; the rest go in attachment points. Put the size on
a ratchet: shrinking is free, growth must say why it is universal. Never
cut a load-bearing rule to move the number. See `orientation-kernel.md`.

## The Memory Surface

**Layer:** invariant

Why: without a record, a worker with no memory repeats old mistakes or
re-proposes ideas already rejected.

The repository's bookkeeping is a memory people and agents read the same
way. Open issues are work in flight; closed issues are what was tried
and learned; labels are a small, stable vocabulary; PR and commit
messages say why. The tracker is a binding; the principle is not.

- **Search before you build,** closed issues included.
- **Claim before you start,** so two agents never work an issue silently.
- **A "needs a human decision" label means stop** and wait.
- **Every bug you find gets an issue,** even if fixed in the same commit.
- **Close an issue only when its definition of done is met.**
- **Never overwrite an issue body for a status update.** Comment. See
  `first-memory-surface.md` to start a memory surface from nothing.
- **A zero result proves nothing.** Semantic search wants a sentence; a
  lexical index wants two or three distinctive words. Back one with the
  other, or with a file-scoped history search.

## The Chart and the Ship: Attachment Points

**Layer:** contract

Why: a cold-started agent can afford neither to read the whole
repository nor to read none of it and guess.

The content is **the ship**. A computed map of how it connects is **the
chart**, built by `{{CHART_SCAN_CMD}}` and queried by
`{{CHART_QUERY_CMD}}`. When they disagree, the ship is right. A named
neighborhood for one recurring task is an **attachment point** (AP).

1. Sync the shared branch.
2. Read the universal onboarding AP once (this file, until you have more).
3. State your task in one line and query for its AP. If none fits, say so.
4. Read only that neighborhood as required; the rest is reference.
5. Run the AP's entry commands to confirm the machinery still works.
6. **Re-clip when scope grows.** Editing files your AP does not name is
   scope drift; query again first.

Date every AP and run `{{STALENESS_CHECK}}` on a schedule. Never commit
the generated chart; commit the scanner and let it regenerate.

## Many Agents, One Tree

**Layer:** contract

Why: shared git state turns small slips into silent data loss when more
than one agent works at once.

1. **Merge `{{DEFAULT_BRANCH}}` in before you start** and when you fall
   behind. Never rebase shared history.
2. **One uniquely named branch per agent.** Merged branches are evidence;
   never delete them.
3. **The index is shared.** Commit by explicit path, never "everything".
4. **Never amend a commit on a shared branch.** Add a new one.
5. **A red build is often not yours,** and a sibling's fix is not proof
   the bug is fixed. Check what you touched, and read their diff.

## Sessions End, Contexts Compact, Clones Are Shallow

**Layer:** invariant

Why: the worker's environment and its context are both temporary, and
it does not notice when either is cut.

- **Anything uncommitted vanishes** when the session ends.
- **A compacted context is a partial memory.** Treat your own summary as
  carried, not checked; re-read the record before any high-risk step.
- **No destructive git command** (`reset --hard`, `clean -f`, bulk
  delete) while uncommitted work exists. Delete by exact filename.
- **A checkout may be shallow,** so a daily job can look like it ran
  once. Deepen it, or read the job's status file, before any "how often".

## Compaction and Succession

**Layer:** contract

Why: a long-running seat such as the coordinator regresses at
compaction without knowing it; only the written record survives intact.

Incident: six coordinators in a row broke a written rule to start a
successor before their first compaction, because it relied on memory.

- **Start the successor before the first compaction:** a living handoff
  issue, a read-in, an exam graded against the record, a written release.
- **Re-certify after every compaction.** Push, delete and send stay
  locked until the seat answers about eight questions from source, not
  from its summary. That proves mechanics, not judgment, so a full
  read-in of the plan of record follows.
- **Label every handoff line** "checked" (re-read at source) or
  "carried" (from a summary).
- **Audit the handoff with a read-only lane.** One audit of 54 items
  found 24 missing, including the definition of done.
- **Pin a "read this after compaction" note** (why, state, plan, rules),
  and park unpushable work on a held branch, never on disk only.
- **Make it mechanical.** A rule carried by memory loses to forward
  motion. A hook on start or compaction is the binding; the handoff and
  the exam are the contract. The routine: `.claude/commands/succession.md`.

## Handoff Discipline for Sandboxed Agents

**Layer:** contract

Why: a sandboxed agent cannot take irreversible external actions, so
some work must end in a handoff a person can act on at once.

- **Do not chase bugs you cannot reach.** Identical instant replies
  from every URL are the sandbox boundary, not the service.
- **Plate every handoff finished:** exact command or link, inputs, one
  sentence of why, steps in order, "irreversible" said where it applies.
  Dashboard steps go one paste-ready line at a time. Never take a secret
  in chat.
- **Redesign to remove a handoff** where you can: a committed file can
  replace a setting the agent cannot change.

## Asking the Human

**Layer:** contract

Why: a question the agent could have answered spends the human's
attention and stalls the work; silence spends their trust.

Incident: four coordinators sent reversible calls up as rulings and were
told to decide them; another left the human asking what was happening
after more than ten minutes of silence in a long tool chain.

**Four tests before any ask, in order:**

1. **Is it yours?** Reversible and in your remit: decide, record why.
2. **Is it already ruled?** Search the record.
3. **Can a peer answer it?** A reviewer, a manager seat, the orders.
4. **Is it a stop class not yet granted?** Only then is it the human's.

**Then ask once, numbered, with a default:** each item carries your
recommendation and what you will do if there is no answer. Three or
four asks at most. Send **one status line before any long chain** and
one as each thing lands. Separate verified from guessed. A tool's
permission refusal is not a ruling: ask for the rule, never route
around it.

## Parallel by Default: Lanes and the Coordinator

**Layer:** contract

Why: most work shares no dependency, and serial work wastes what a
fleet exists to give.

- **Read-only recon is free.** Aim it at what nothing measures yet.
- **Writing lanes get disjoint scopes:** owned files and a do-not-touch
  list.
- **Only the push is serial.** A second push while a verdict is in
  flight cancels the first. Waiting is never a reason to idle.
- **A lane's report is evidence, not proof.** Re-run what matters at
  commit time.

**The coordinator** reviews lanes, commits verified work by named path,
runs the push queue and holds the human dialogue, and little else. More
than two or three tool calls on one problem means it belongs in a lane.
Incident: every change went through one coordinator at about a batch an
hour; the merge funnel was the bottleneck, and it was the coordinator.

### The express lane (designed, not yet measured)

**Layer:** contract

- A lane pushes only to its own lane branch, which never merges itself.
- The coordinator checks it merges cleanly against its own head, then
  pushes the verified commit to a branch the normal gates land.
- At most three in flight; the riskiest goes first and alone.
- Never express: flag flips, sends, money, secrets, deletions, database
  migrations, new public copy.
- Serialize only lanes that touch the same shared or generated files.

### Lane rules learned

- **A lane sharing the coordinator's tree never writes git state:** no
  commit, restore, checkout, reset, stash or worktree. It writes files
  and reports. An isolated lane pushes only to its own lane branch.
- **Every lane prompt says what is pre-approved.** A lane stuck on a
  permission prompt stalls silently.
- **Archive finished lanes the turn they land.** With twenty or more
  live, coordination cost dominates.
- **Heavy suites take turns on a lock;** concurrent ones ran out of memory.
- **Pin the lane environment to match CI,** or say the gates are blind.
- **Land the plane at a usage cap:** each lane commits to its own branch
  and stops, a script with no model pushes only on green, and a resume
  is scheduled.

See `running-a-fleet.md` and `.claude/commands/coordinator.md`.

## The Turn Is the Bill

**Layer:** capability (re-measure each model generation)

Why: with current models, cost tracks how often a worker returns to the
model and how much context it re-reads, not how much it writes.

- **Wait inside one command:** loop sleep-and-check in one shell call.
- **Report once,** in a fixed shape, numbers first. No news, no message.
- **Read slices, name fields, batch independent calls.**
- **Use the cheapest model that can answer** for that seat's stakes.
- **Cost is a lens, not a stop.** A spend number is never the target.

## ADBTC and Push on Green

**Layer:** contract

Why: commits are local and reversible; the gates decide when a change
lands, and a human keeps the classes that cannot be undone.

**A**nalyze, **D**esign, **B**uild, **T**est and **C**ommit run freely.
Pushing follows a rule:

- **The coordinator pushes when preflight, the meta-suite and the
  coverage ratchet are green on a quiet tree** (no verdict in flight, no
  sibling mid-edit). Red is not green. Cannot-measure is not green.
- **Five stop classes wait for a human yes, per push:** customer-facing
  sends; money; secrets (creating, rotating, exposing); deletions or
  history rewrites; public surfaces.
- **A plain "hold" from the human stops every push** until lifted. An
  **out-of-band brake** stops scheduled work and restores exactly what it
  stopped (the brake is a contract; its mechanism is a binding).
- **A branch never rewrites the gate that judges it.** Gate changes go
  to a human.
- **Report state honestly:** committed, pushed, merged or shipped.

A team that wants a human on every push sets that in the overlay below:
a stricter setting, not the default.

## SHIPPED Is Not MERGED Is Not DONE

**Layer:** contract

Why: these are three different claims, and blurring them is the
commonest way an agent over-reports progress.

- **MERGED:** landed on `{{DEFAULT_BRANCH}}`. A fact about tooling.
- **SHIPPED:** it ran for real, with evidence such as a job log or a
  real output. Name the check you observed.
- **DONE:** shipped, and the failure it prevents has stopped, measured
  in production over real time.

Dispatch the first run of a NEW scheduled job right after merging. But
**never hand-dispatch an existing job that writes the real record** to
test a fix; its scheduled run is the production check. Incident: four
hand runs in one day rebuilt a saved day and set off a false replay
alarm.

Passing tests is necessary, not sufficient. **The hold is derived:** for
a defect rate with daily baseline `λ` and dispersion `φ` (burstiness),

```
N = clamp(ceil(3 · φ / λ), floor, cap)
```

The `3` is `ln(1/0.05)`: a still-broken process looks quiet that long
less than 5% of the time by luck. Skipping `φ` understates bursty
failures. Past the cap, call it "extended watch". It is a detection
test, not a certainty test; say so when you report DONE.

## Physician, Heal Thyself, and the Opposite Rule for Gauges

**Layer:** invariant

Why: a product should absorb its own failures, but an instrument that
hides its blindness is trusted more than one that breaks.

**The product path recovers quietly:** fall back, retry then log, skip
what is optional. A user sees a result or silence, never a stack trace.

**Anything that measures does the opposite.** Every gauge has three
states: `clear` (looked, fine), `breach` (looked, not fine) and
`cannot-measure` (could not look; name what failed). "Nothing found"
never stands in for "could not check".

**Only a clear verdict may write to the record.** Otherwise keep the
prior state byte-identical and go loud. The same failure taught this
four times in two weeks:

1. A daily "what shipped" summary said nothing shipped on a day of more
   than twenty merges, because its reader could not see the merge log.
2. A payment reader that could not see payments lapsed a paying customer.
3. After data moved out of the repository, readers read about a third
   of the history and reported as if it were whole.
4. A verifier that ran out of time wrote an empty ledger as the record,
   and it was served for about two hours.

Keep exit status through pipes; a missing input is never an empty one.

## Goodhart's Law: A Measure That Becomes a Target Stops Measuring

**Layer:** invariant

Why: once someone moves the number instead of the thing, the number
reports healthy long after the system is not.

- The tell: an honest and a cheap way to move it exist, and the cheap
  way wins, like a count of "independent sources" counting copies.
- **Never hand-edit a baseline, threshold or date to go green.** Fix the
  check or fix the thing. Derive limits from measurement.
- **Never pad a number you were given.** A floor is not a total.

## The Alarm Is Often the Bug

**Layer:** invariant

Why: a fluent wrong cause is easy to generate, and an alarm is only as
good as the instrument behind it.

- **Check the instrument before the number.** Confirm a spike against an
  independent signal; check whether the instrument changed before
  reading a step in a series.
- **Measure before you diagnose.** A fix built on gaps in a log failed
  at the same wall; a per-phase profile then found one function taking
  over 80% of the run.
- **An alarm that is always red is never read.** Triage first: of
  sixteen "broken" jobs, twelve were out of disk and one was a real bug.
- **The cause is often upstream** of the alarm. An unregistered closure
  is not a closure.

## Study to the Test

**Layer:** invariant

Why: a module is worth what it does for the thing you deliver, not for
an internal score.

- **The test is the outcome.** A count without a denominator is a rumor.
- **Keyword matching is not reasoning.** Ask whether this evidence
  supports this claim.
- **Validate against something that can disagree with you:** a real
  outcome, a frozen baseline, an independent judgment.
  `{{METRICS_MODULE}}` is the referee for whether a change helped.

## Independent Review Beats Self-Review

**Layer:** contract

Why: a model grading its own work shares its own blind spots.

Incident: an outside reviewer caught two faults in a coordinator's push
that its self-check had passed: an exit status lost through a pipe, and
a missing input read as an empty one.

A change that matters is read by a reviewer that did not write it: a
fresh session, another model or vendor, or a person. A sub-agent you
spawned with your own framing is not independent. Give the reviewer the
diff and the goal, not your conclusion, and record what it found.

## Canary Before Fan-Out

**Layer:** invariant

Why: a failure on one instance is cheap; the same failure everywhere at
once is many incidents and lost trust in the next rollout.

Ship to one observable instance that shares the real risk, run it for
real, and spread only after it holds as long as DONE requires. Name the
proof in advance and make rollback one step. **Canary your own
refactors too:** a renamed variable once took a public data build down
for about eleven hours.

## One Source of Truth, One Canonical Tool

**Layer:** contract

Why: a copy fails twice, as a fix that reaches one copy and a copy that
misses what nobody pasted; and agents in a hurry reinvent tools.

- **A new instance of an existing shape is a one-row data change.** If
  it takes more than about ten lines of diff, fix the abstraction first.
- **Check the capability registry before you build** (problem class,
  canonical tool, consumers), and extend what is there. A merge gate
  (`{{CAPABILITY_AUDIT_CMD}}`) fails a build that duplicates a
  registered tool. Register new capabilities in the change that adds them.

## Nothing Stays Stuck

**Layer:** invariant

Why: a worker that forgets never comes back for an item nobody owns.

- Every queue item has a machine-checkable owner, a terminal rule and a
  dated window. Retries stop after a fixed count and leave a record.
- **Every queue is bounded.** At its stated maximum it refuses loudly or
  sheds by a written rule. It never grows silently.
- Unclaimed items are re-queued onto a report people read; items
  waiting on a human show their age. A dated gate gets an owner early.

One scheduled checker reports each queue as moving, stalled or waiting.

## You Don't Need Permission to Make It Better

**Layer:** contract

Why: asking about a thirty-second fix costs more than making it and
letting a reviewer revert it.

Fix a small, reversible improvement next to your work in the same
commit, and note it. Not covered: stop classes, shared state outside
your branch, scope creep. Broad, shared or hard to undo: ask.

## Rulings Are Written Down the Same Day

**Layer:** contract

Why: a ruling held only in a conversation is lost at the next
compaction or handoff.

Incident: a human restated the same ruling four times, because the first
three lived only in conversation.

Write each ruling into the standing orders (or this file) the same
session, dated, with a one-line why, and flip any switch it names in the
same turn. Paraphrase the rule; never depend on quoting the person. A
check counts rulings cited in handoffs or issues with no written row,
and goes red above zero.

## Clean the Kitchen as You Cook

**Layer:** contract

Why: every fresh agent reads through whatever mess exists, so tidiness
sets the cost of the next agent's orientation.

- **Undo side effects before committing,** and close the loop in the
  session that opened it. No half-built abstraction "for later".
- **Re-check after committing and pushing** that local and remote
  agree, and shrink any ratchet you grew or name why it grew.

End of session: run the meta-suite if you changed structure; give every
bug an issue and every worked issue a status comment; bump the date on
any AP you touched; run `{{ROT_SCAN_CMD}}` and act on it; leave no
untracked files; state each change as committed, merged, or shipped and
verified, naming the check still pending.

### Append, never rewrite

**Layer:** invariant

Why: a repair by rewrite destroys the evidence the next stateless worker
needs to understand what happened.

A missing trailer or citation goes in a backfill ledger, not an amended
commit. A bad record is restored by a new commit that appends the good
state. Old branches are renamed, never deleted. In one busy fortnight
every proposed rewrite was refused, and every append-only repair held.

## Bring Your Own Gates

**Layer:** contract

Why: the kit ships templates, not your stack's tools, so each gate is
defined by what it must do.

- **`{{TEST_RUNNER}}`:** the one command every agent and CI use.
- **Preflight (`{{PREFLIGHT_CMD}}`):** checks selected from the diff.
  Selection also covers deletions (a deleted file leaves no path to
  select on, so check what referenced it), workflow files that name
  secrets, tags carried inside data, and string pins.
- **Meta-suite (`{{TEST_RUNNER}} {{META_TEST_PATH}}`):** fast checks of
  the repository's shape, quick enough that nobody skips them.
- **Coverage ratchet (`{{COVERAGE_RATCHET_CMD}}`):** a guarded measure
  that moves only the safe way and blames only what the branch changed.
- **`{{STALENESS_CHECK}}`:** flags anything stale that claims to be current.
- **`{{DOMAIN_CRITICAL_MARKER}}`:** tags the few user-facing tests the
  critical path gates on. Mark sparingly.
- **`{{METRICS_MODULE}}`:** reads production data; the referee for DONE.

**Local gates lie both ways.** A red is often the environment: a missing
package, another interpreter version, memory exhausted by a concurrent
suite. A green misses what preflight could not select. Each cost a CI
cycle or a red main at least once. Tests read fixtures, never live
artifacts. Agents without database access read derived data committed
on a schedule to `{{DATA_DIR}}`, under a retention policy.

## Accessibility Is Non-Negotiable

**Layer:** contract

Why: a surface some readers cannot use is broken for them, however it
looks to everyone else.

- **Color is never the only signal.** Pair it with text, shape, an icon
  or position. Does it still make sense with the color removed?
- **Typography stays dyslexia-friendly:** left-aligned, never justified;
  generous line height; short lines; no long all-caps runs; plain words.

Also: language attribute, skip link, landmarks, unskipped headings,
decorative marks hidden from assistive tech, contrast, visible focus,
reduced motion, big touch targets. Automate checks on every new surface.

## Name What You Build (optional)

**Layer:** contract

Why: a build that names the property it serves is easier to review and
harder to let drift.

Optional; the kit stands alone. If your team also uses the Attention
Factory (the paper and its 15 public statements, CC BY 4.0, Evolution
Labs), a build or issue may name the statements it serves, by name:
CONSTRUCTOR, HYPERGRAPH, STATUS, ATTENTION, ADJACENCY, HISTORY, WATCH,
OUTPUT, DELTA, REPLAY, EXPANSION, STOP, MEASURES, BOUNDARY, CLOSURE. Read
each statement in the paper itself; do not paraphrase it into a slogan. Append, never rewrite is HISTORY; a lane
proposes and the coordinator admits, as in CONSTRUCTOR and EXPANSION.

## {{PROJECT_NAME}} Overlay

**Layer:** binding

Why: settings differ by team; keeping them here keeps the rules general.

- Push setting: push on green (default), or a human on every push.
- Extra stop classes: {{PLACEHOLDER}}
- Standing orders live at: {{PLACEHOLDER}}
- The brake lives at, and may be pulled by: {{PLACEHOLDER}}

## Closing Note

**Your only lasting memory is what gets written down.** Write what you
learn, search before you re-derive, and keep this file short.
