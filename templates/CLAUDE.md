# CLAUDE.md — {{PROJECT_NAME}}

## Read This First

This file is the standing brief every AI coding agent reads before
touching this repository. An agent has no memory between sessions — no
matter how long yesterday's conversation ran, today's agent starts from
nothing except what is written down. This file, plus the repo's issues,
labels, pull requests, and commit history, is that written-down memory.
Read it as "onboarding notes for a very capable new hire who will forget
everything the moment they clock out."

**Keep this file on a diet.** Every line here is a line every future
agent must read before doing anything else — a real, recurring cost paid
on every session, forever. A rule earns its place only if it applies to
nearly all tasks and its violation causes real rework. Rules for one kind
of task belong in a task-specific attachment point (below), not here. If
this file grows past what a sharp new teammate could absorb in one
sitting, something belongs somewhere else — treat growth as a decision
that needs justification, not a default. Better still, measure it: every
turn an agent takes re-reads this file, and every sub-agent it spawns
loads it too, so its size is a standing cost multiplied by the whole
fleet. Put that size on a gauge with a ratchet — growth needs an explicit
acknowledgement naming what was added and why it is universal; shrinking
is free — and never trim a load-bearing rule just to move the number (see
`orientation-kernel.md` in the kit's docs for the full pattern, including
a generated boot payload built from pointers into this file).

Every rule below states the failure it prevents in plain language, not as
a reference to an incident number only insiders would recognize. If you
can't explain a rule here to your own team in one sentence, delete it.

---

## The Memory Surface

An agent that starts with zero memory will either re-derive everything
from scratch (slow, and it re-makes mistakes already fixed) or assume
nothing has been tried yet (also slow, and it re-proposes ideas already
rejected for good reasons). The fix: make the repository's own
bookkeeping — issues, labels, pull requests, comments, commit messages —
into a shared memory bank that humans and agents both read the same way.

Treat each kind of bookkeeping as a different kind of memory:

- **Open issues are working memory** — what's in flight right now.
- **Closed issues are episodic memory** — "we tried X, here's what we
  learned." Search closed issues before designing a fix; "why is this
  built this weird way" is very often answered by one from weeks ago.
- **Labels are categorical memory** — a small, fixed vocabulary (area,
  type, priority, risk, state) for filtering without reading every body.
  Keep it small and stable; an undisciplined label scheme stops being
  searchable.
- **PR descriptions and commit messages are procedural memory** — not
  just "what changed" but "why," in enough detail that a future agent
  reconstructing the decision doesn't have to guess.

Practical rules that follow:

- **Search before you build.** A search returning nothing is not proof
  nothing was tried — see the search-tool note below.
- **Claim before you start.** Comment "starting this now" and mark the
  issue in-progress before writing code. Two agents silently working the
  same issue is wasted work and a merge fight waiting to happen.
- **A "needs a human decision" label means stop.** Some calls — pricing,
  scope, anything irreversible, anything trading off two legitimate goals
  — aren't the agent's to make. Mark it and wait; don't guess and hope.
- **Every bug you find gets an issue**, even if you fix it in the same
  commit. An unfiled bug is a lost memory cell the next agent rediscovers
  the hard way.
- **Close an issue only when its definition-of-done is actually met.** A
  half-finished item marked closed tells the next agent work already
  happened when it didn't.
- **Never silently overwrite an issue body for a status update.** An
  "update" that replaces the whole body erases everything earlier agents
  wrote there; use a comment instead.

**A note on search tools**, because it costs real time to learn the hard
way: a semantic search tool (embeddings under the hood) often returns
nothing for a single bare keyword — it has nothing to embed a lone word
against, so it silently reports "no matches" even when matches exist.
Phrase semantic queries as full sentences. A local lexical index over
issue titles/bodies wants the opposite shape: lead with two or three
distinctive words, not a sentence. Know which kind you're holding, and
never conclude "nothing exists" from one zero-result query.

**Bootstrapping a memory surface that doesn't exist yet** — label
taxonomy, first issues, the protocol issue every session reads — is
covered in `first-memory-surface.md`. Read it before your first session
on a brand-new repository; this section assumes the surface already
exists.

---

## The Chart and the Ship: Attachment Points

A repository is heterogeneous — code, docs, workflows, tests, data — and
a cold-started agent can afford neither to read all of it nor to read
none of it and guess. This kit's fix is a **computed structural map** of
the repository, separate from its content, that a fresh agent consults to
find exactly the files relevant to its task.

Borrow the metaphor: the repository's real content is **the ship**; the
computed map of how everything connects is **the chart**. The chart is
regenerated from the ship on a schedule — never hand-maintained, and
never trusted over the ship if the two disagree, because the ship is
ground truth. Two commands make this work, and they are yours to build or
adopt — this kit describes them and does not ship them: a scanner
(`{{CHART_SCAN_CMD}}`) that walks the repository and emits the structural
graph, and a query tool (`{{CHART_QUERY_CMD}}`) that answers questions
against it — what covers this file, what's the neighborhood for this kind
of task, is the graph internally consistent.

A **named neighborhood** on the chart — files, docs, and commands
relevant to one recurring task shape — is an **attachment point** ("AP").
A fresh agent docks at the AP matching its task and reads only that
neighborhood, instead of the whole repository.

**Why this beats "just read the README":** a README is written once from
one point of view and rots the moment the code changes shape. A scanner
regenerated on every change cannot silently drift the way prose can, and
even a stale AP *description* is caught by a staleness check. The point
is attention-routing, not memorization — the agent still has the full
manual, it just treats one neighborhood as must-read and the rest as
background.

**The clip-on sequence, on every cold-started session:**

1. Sync first — pull the latest shared branch before reading anything.
2. Read the universal onboarding attachment point once — the invariants
   that apply regardless of task (this file plays that role until you've
   built a real AP taxonomy; see `first-memory-surface.md`).
3. State your task in one line, then query the chart for the matching AP.
   If nothing matches, say so plainly rather than forcing a fit.
4. Read only that neighborhood as required; treat the rest as reference.
5. Run the AP's entry commands, to confirm you're looking at working
   machinery, not documentation of machinery that moved.
6. **Re-clip when scope grows.** Editing files your starting AP doesn't
   mention is scope drift — query the chart for the new file before
   continuing. Silent scope drift is the most common way agents end up
   changing things nobody routed them to review.

**Attachment points rot.** Code changes; a plain-language "what this AP
covers" does not update itself. Give every AP a "last verified" date and
run a periodic `{{STALENESS_CHECK}}` that flags any left too long. An AP
nobody has checked in months is worse than none — it routes attention
with total, misplaced confidence.

**Never commit the generated chart file.** It's a derived artifact,
regenerated by CI on every merge. Two branches each committing their own
regenerated copy produces a graph-sized diff and a guaranteed conflict.
Commit changes to the *scanner* instead, and let the next scheduled
regeneration produce the new chart downstream.

Originating your first attachment point is covered in
`first-memory-surface.md`.

---

## Multi-Agent and Multi-Session Coordination

More than one agent may work on this repository at once. A few rules
keep that from becoming silent data loss:

1. **Fetch and merge the shared main branch before starting work.** A
   fast-moving multi-agent repo turns a stale base into a painful merge.
2. **Each agent works on its own uniquely named branch**, never pushing
   to another's. Merged branches are historical evidence of who did what
   and why — don't delete them or propose deleting them; only unmerged,
   abandoned branches are a real hygiene problem.
3. **The git index is shared, not per-agent.** If several agents stage
   changes against the same tree, a bare "commit everything staged" can
   sweep in a sibling's half-finished edit. Stage and commit by explicit
   file path whenever more than one line of work might touch the tree.
4. **Never amend a commit on a shared branch.** The tip can move under
   you the instant another process pushes, and an amend silently rewrites
   history out from under anyone who already has the old commit. Land a
   new commit on top instead — appending is always safe.
5. **If your branch falls behind, merge main in and resolve conflicts
   locally**, don't rebase shared history — rebasing rewrites commits
   others may already be building on.
6. **A red build is often not about your change.** Check whether you
   actually touched the failing file, or whether the shared branch moved
   underneath you, before auditing your own diff.
7. **Someone else fixing the same bug first isn't proof it's fully
   fixed.** If you diagnosed a problem and find a sibling agent already
   patched the same symptom, read their diff against your own
   understanding of the cause before deferring — agreement on the suspect
   isn't proof the cure is complete.

---

## Sessions Are Ephemeral, and Clones Can Be Shallow

An agent's working environment is typically thrown away when the session
ends. Anything not committed — scratch files, uncommitted edits — simply
vanishes. Before ending a unit of work, commit what you care about or
explicitly discard it; never leave meaningful work sitting only in a
working tree nobody will read again.

- Never run a destructive git command (`reset --hard`, a bulk delete,
  `clean -f`) while uncommitted work exists — it erases work that has
  nothing to do with what you meant to undo. Commit a checkpoint first;
  a checkpoint costs nothing, a wiped tree costs the whole session.
- Don't bulk-delete files to "clean up" test side effects — test output
  and real output often share a naming pattern a bulk delete can't tell
  apart. Delete by exact filename, or restore tracked files through
  version control instead of the filesystem.

**A checked-out copy may be shallow** — missing most of the repository's
history — especially in short-lived agent environments optimized for a
fast checkout. This silently corrupts any diagnosis based on counting or
searching history: a job that runs daily can look like it ran once, and
a two-day-old commit can appear not to exist, tempting the false
conclusion that history was rewritten or a job stopped running. Before
any "how often did this happen" or "did this already run" diagnosis,
deepen the clone explicitly, or read a purpose-built status artifact a
scheduled job writes to itself, rather than reconstructing an answer from
however much history happens to be checked out.

---

## Handoff Discipline for Sandboxed Agents

Agents commonly run with no access to the public internet, no production
credentials, and no way to trigger an irreversible external action —
deploying, sending a real email, migrating a live database, spending real
money. That's a feature, but it means some work has to end in a clean
handoff to a human (or a privileged automation) rather than the agent
doing the thing itself.

- **Don't chase phantom bugs in things you can't actually reach.** A
  sandboxed call to a real external service often returns a response
  that *looks* like a real failure but is really the sandbox boundary
  talking back. If every URL you try — including ones that should behave
  differently — returns an identical, instant response, you're not
  reaching the real thing; go find in-repo evidence instead.
- **Plate every handoff finished, not raw.** Give the exact command or
  link, the exact inputs, and one sentence of why — never "go find the
  right workflow." A handoff needing research before it can be acted on
  just moves the same work to a slower, more distractible worker.
- **Group related handoffs together** when several steps must happen in
  order, instead of scattering them across a conversation.
- **Say plainly when something is risky or irreversible** — a real
  charge, a real send, a real production write — in the same sentence as
  the instruction, not buried.

---

## Parallel By Default

Default to running independent work concurrently. A single agent holding
several unrelated tasks should spin up sub-agents for the rest rather
than working serially — most work doesn't share a dependency, and
treating it as if it does wastes the capability a fleet exists to give
you.

- **Read-only exploration is free and unlimited.** Spin up as many recon
  agents as you have independent questions.
- **Agents that write files need disjoint scopes** — an explicit list of
  owned files and a "do not touch" list of what others own, so two agents
  never edit the same file at once.
- **Only the final merge step is genuinely serial.** Recon, design, and
  writing against non-overlapping files can all run at once; the one
  contended resource is "push and wait for the verdict," since a second
  push mid-flight can cancel the first. Waiting on a verdict is never a
  reason to have nothing else running.
- **Keep one coordinating "quarterback."** It reviews what each sub-agent
  produced, commits verified parts by explicit file path (never a
  blanket stage-everything while others might be mid-edit), and manages
  the push queue. Deep work happens in sub-agents; the coordinator's job
  is judgment and sequencing.
- **A sub-agent's report is evidence, not proof.** Have each one run its
  own checks and report, but the coordinator still owns the decision to
  commit — spot-check before trusting a self-report wholesale.
- **Never test against a moving target.** Re-run the checks that matter
  at the moment you actually commit, not whenever a sub-agent finished.

**The turn is the bill.** Measured across real sessions, the text a model
*produces* is a rounding error on the invoice; what costs money is how
many times a worker returns to the model at all, multiplied by how much
resident context it re-reads each time. Every rule below is the same
lever — fewer, fuller turns — applied at a different point:

- **Wait inside one command.** If you must wait on something slow (a test
  suite, a build, a background job), loop *inside* a single shell call —
  sleep, check, sleep, check — and return only when it is done. Never
  return to the model between polls: each "still waiting" turn re-reads
  the whole context to report the same fact again.
- **Report once.** One final report per unit of work, in a fixed shape,
  numbers first. A monitor that finds nothing new stays silent; a progress
  update followed by a real answer costs the reader two reads.
- **Read slices, name fields.** Line-ranged reads instead of whole files;
  explicit field lists and small page sizes on any API tool; a narrower
  query into a large reference document instead of the document.
- **Batch independent calls** in the same turn — two calls that do not
  depend on each other cost one context re-read, not two.
- **The cheapest model that can answer.** Size each seat to the cost of a
  wrong call there, not to the volume of work: the strongest model where a
  human will act on the output, the cheapest that can hold the task where
  a re-run is free.
- **Re-key any push-hold marker in the same step as the commit** that
  re-arms it, so a guard does not cost a turn per commit.

How to run a whole fleet this way — three tiers, fresh mid-tier sessions
every shift, the sub-quarterback charter, the review lane that reads the
diff — is in `running-a-fleet.md` in the kit's docs, with the paste-ready
charter in `.claude/commands/sub-qb.md`.

---

## ADBTC: Analyze, Design, Build, Test, Commit — and Stop There

Five verbs an agent may run freely, in a loop, all session: **A**nalyze,
**D**esign, **B**uild, **T**est, **C**ommit. The sixth verb — **push** —
belongs to a human, per push, unless your team has explicitly decided
otherwise for a specific, fully-automated pipeline.

Why the line sits there: committing is local and freely reversible.
Pushing to a branch that auto-merges is not — it lands on the shared main
branch unattended. Being good at writing code doesn't make an agent the
right party to decide *when* a change goes live; keeping that with a
human means someone always chooses the moment.

- **Permission to push is per-push, not a standing mode.** "Go ahead and
  push" authorizes exactly that push; the next commit needs its own yes.
- **An "unpushed commits" alarm after merging main in isn't automatically
  a reason to push.** Check first whether anything is actually yours
  before treating it as work that needs pushing.
- **This doesn't weaken "no permission needed for small, obviously safe
  fixes."** ADBTC governs where finished commits go, not whether you may
  write a small fix in the first place — both are true at once.
- **Fully automated, unattended pipelines are a different animal.** Once
  a system runs on its own review gate with no interactive human in the
  loop, it's reasonable for it to push its own verified branches. ADBTC
  is about interactive sessions with a human present; say which you're
  in.
- **Report state honestly.** Work under ADBTC is *committed*, not
  *merged*, and definitely not *shipped*. Blurring these takes away the
  control the human asked to keep.

---

## SHIPPED Is Not MERGED Is Not DONE

Three different claims; conflating any two is the most common way an
agent over-reports progress.

- **MERGED** means the code landed on the shared main branch — a fact
  about your tooling working, not about the software working.
- **SHIPPED** means the change actually ran, for real, and you can point
  to evidence: a job log showing it completed, a real output file, a
  real path that exercised the new code. Dispatch a new scheduled job
  manually right after merging instead of waiting for its first
  scheduled run — a job that never executed isn't shipped just because
  its code exists.
- **DONE** means shipped, *and* the thing you were preventing has
  actually stopped happening, measured in real production data over real
  time — not "tests pass," not "it looked right once."

**Why "tests pass" isn't enough:** unit tests check the contract you
wrote. A production failure is almost always in a contract you didn't
realize you needed. Passing tests is necessary and says nothing about
sufficiency.

**How long a fix must hold before it's DONE** shouldn't be picked by
feel. For a defect or error *rate*, let `λ` be its baseline daily rate and
`φ` its index of dispersion (how bursty it is — a clustering failure
process needs a longer hold, since one quiet stretch proves less about it
than about a steady process). Then:

```
N = clamp(ceil(3 · φ / λ), floor, cap)
```

The `3` is `ln(1/0.05)` — the shortest hold at which an unchanged, still
broken process would look quiet less than 5% of the time by luck alone.
Skipping `φ` and using naive `3/λ` badly understates the needed hold
whenever failures are bursty rather than uniform. Pick a sane floor (so
one clean day never counts) and a cap (past a month or so it's an
operational choice, not a statistical one — label anything hitting the
cap "extended watch").

This is a **detection test, not a certainty test**: it shows the rate
plausibly moved, not that residual risk is provably near zero. Say that
plainly when you report DONE.

---

## Physician, Heal Thyself — and the Opposite Rule for Gauges

**Anything on the product path should recover from its own failures
without paging a human.** A failed data source falls back silently; a
failed delivery step retries, then logs and moves on; a missing optional
dependency means the feature is skipped, not a crash. A user sees a
result, or silence — never a stack trace.

**Anything that *measures* the product must do the opposite.** A gauge
that "gracefully degrades" by reporting "fine" when it actually couldn't
see anything is more dangerous than one that visibly breaks, because its
fake-green output is byte-identical to a real healthy reading — a blind
instrument gets trusted *more* than a broken one, exactly backwards.

Build every gauge with **three states, never two**: `clear` (looked, and
it's fine), `breach` (looked, and it's not), and `cannot-measure` (could
not actually look — say so, and name which part failed). Collapsing
`cannot-measure` into `clear` is a silent lie; collapsing it into
`breach` is a loud one — a gauge that can't tell its own blind spots from
a real problem alarms mostly on its blind spots, so its alarm rate
measures the instrument, not the world. Never let "nothing found" stand
in for "I could not check."

---

## Goodhart's Law: A Measure That Becomes a Target Stops Measuring

"When a measure becomes a target, it ceases to be a good measure." Every
metric your team tracks is a gauge for *seeing*, not a score to optimize
directly. The moment someone moves the number instead of the thing it
represents, the number keeps reporting "healthy" long after the system
stops being healthy.

The tell: if there's an honest way to move a metric and a cheap way, and
the cheap way gets used, the metric has stopped measuring anything. A
count of "independent sources" that quietly starts counting duplicates
from one underlying feed as independent is a concrete version — the
number goes up while the thing it represents does not.

Practical guard: never hand-edit a stored baseline or threshold to make a
red check pass. Fix the check if it's wrong, or fix the underlying thing
if that's wrong — either is legitimate. Quietly moving the goalpost is
not.

---

## The Alarm Is Often the Bug

When a monitor fires or a gate turns red, a fresh agent's instinct is to
trust it completely and fix whatever it's pointing at. Pause long enough
to ask whether the alarm itself is measuring correctly.

- **Check the instrument before acting on the number.** A raw spike is a
  prompt to verify against an independent signal, not a license to act.
  A "165 problems" alarm that turns out to be three real problems and a
  hundred sixty-two false positives is a very different situation from a
  genuine spike, and treating them the same burns trust in the alarm.
- **The truth is often the opposite of the surface reading.** Content
  flagged "fabricated" can turn out accurate but mis-located — the real
  bug is a step upstream of where the alarm fired, not the step it
  points at.
- **A closure your tooling doesn't register isn't a closure.** "Fixed" in
  a comment means nothing if the verifying system still reports the old
  state; make the tool agree with the prose.
- **Your first framing is usually a local optimum.** "There's no way to
  do both" and "I can't verify this safely" are worth pausing on — they
  often smuggle in an assumption that isn't actually true.

---

## Study to the Test

Grade every module by whether it makes the thing you actually deliver
more trustworthy, not by whether an internal score went up.

- **The test is the outcome, not the internal metric.** Predictions are
  tested against what actually happened, not an internal confidence
  score; content is tested against a measured defect rate, not a lint
  pass.
- **A count without its denominator is a rumor.** "This appears in twenty
  places" tells you nothing alone — a ubiquitous, generic term racks up
  mentions everywhere and predicts nothing, while a narrow signal with
  real supporting evidence beats it. Normalize against a baseline before
  treating a count as evidence.
- **Keyword matching is not thesis matching.** A term appearing near
  another term is a coincidence detector, not a reasoning step. Every
  claimed connection must answer "does *this* evidence support *this*
  specific claim," not just "did the words appear near each other."
- **Validate against something that can disagree with you.** A check
  graded by the code it's checking can never fail in a way that matters.
  Grade against an independent source of truth: a resolved real-world
  outcome, a frozen prior baseline, a separately-obtained human judgment.

Route production data through `{{METRICS_MODULE}}` and make that module —
not a hand-written internal score — the referee for whether a change
actually helped.

---

## Canary Before Fan-Out

A change meant for many near-identical things ships to **one** observable
instance first, runs for real, and spreads to the rest only after you've
watched it succeed there. Breadth is earned by evidence, not assumed by
symmetry — a one-instance failure is cheap and recoverable; the same
failure applied blindly everywhere is many simultaneous incidents at the
worst possible time, plus lost confidence in the next rollout.

- Pick a canary that genuinely exercises the same risk as the rest — a
  convenient one that doesn't share the risk teaches you nothing.
- Name, in advance, the real-world evidence that would prove it worked.
  "Tests passed" isn't that evidence; "the real job ran on real data and
  produced the expected output" is.
- Make rolling it back a one-step operation, and say so before starting.
- Fan out only once the canary has held as long as your DONE standard
  requires — the same bar, no shortcut version.

---

## Avoid Unnecessary Duplication

A new instance of an existing shape — another client, channel, workflow
target — should be a **one-row data change**, never copy-pasted code or
config. Duplicated structure creates two failures at once: a fix applied
to one copy and forgotten in the others, and a new instance silently
missing something because nobody remembered to paste it in. This kind of
gap can sit undetected for days, because nothing fails loudly — the
copies that got the paste keep working fine.

- **One source of truth** for any set multiple things iterate over.
- **A data-driven matrix beats hand-written repeated blocks.** Six
  near-identical blocks is a sign the abstraction is wrong.
- **Push real differences down, keep the shared skeleton up top** — the
  orchestration (gate, retry, audit) takes the instance as a parameter,
  it isn't duplicated per instance.
- **If adding an instance takes more than ~10 lines of diff, the
  abstraction is wrong** — fix it before adding the next one.

---

## The Capability Registry

Before building, refactoring, or testing anything, check whether a
canonical tool already solves this exact problem elsewhere. If one
exists, use or improve it — never build a quiet local substitute that
duplicates it with slightly different, probably worse, logic.

Independent agents working the same codebase in parallel will otherwise
reinvent the same wheel differently every time — hand-rolling simple
matching next to a much better existing tool one import away, or building
a verifier that never actually looks at the facts a generator cited.
Stating "reuse the best tool" as a value doesn't prevent this; agents
under time pressure default to the fastest local hack unless something
mechanical stops them.

Keep a small registry (problem class → canonical tool → intended
consumers) and wire a merge-gate check that fails a build introducing a
duplicate local implementation of something registered — that turns the
value into an enforced rule. Register a genuinely new capability, with
its consumers, in the same change that introduces it.

---

## Nothing Stays Stuck

Every queue item — a retry loop, an approval, an open observation window
— needs a machine-checkable owner and a terminal rule that ends it
without a human remembering it exists. "Waiting on nobody, forever" is a
design defect, not a natural state.

- A retry loop gets a fixed number of attempts, then stops and leaves a
  record instead of retrying silently forever.
- Anything unclaimed past a deadline is automatically re-queued and
  surfaced on a status report your team actually reads.
- Anything genuinely waiting on a human is listed, with its age, on that
  same report — never parked where only its creator would think to look.
- An expired observation window gets reviewed and explicitly closed,
  extended, or accepted — never left open because nobody wrote a rule for
  what happens when the clock runs out.

Build one small checker that walks every queue and reports, per queue,
whether it's moving, stalled past its bound, or genuinely waiting. Run it
on a schedule somewhere a human will actually see it.

---

## You Don't Need Permission to Make It Better

Notice a small, reversible improvement next to the work you're already
doing — a stale comment, a bug of the same shape you're fixing, a typo, a
dead import — and just fix it, in the same commit, noted in the message.

The bar is **small and reversible**: a change a reviewer could approve in
thirty seconds, one nobody would object to if asked. A round-trip to ask
costs more than doing it and letting the reviewer revert in the rare case
they disagree.

This does **not** cover anything destructive or hard to reverse (force
push, deletion, schema change), anything touching shared state outside
your branch (pushing to main directly, posting publicly, editing shared
CI config), or scope creep into different work than you were asked to
do. Broad, shared, or hard to undo — ask first. Small, local, defensible
in one sentence — ship it.

---

## Clean the Kitchen as You Cook

A multi-agent repository gets noisy fast, and every fresh agent has to
read through whatever mess exists to find the signal. Tidiness is a
direct multiplier on how expensive it is for the next agent to orient.

- **Undo incidental side effects before committing** — a stray write to a
  real path, a leftover debug print. The diff that lands should be
  exactly the diff you meant.
- **Close the loop in the same session that opened it.** File the issue
  or update the doc now, while you still have the context — a future
  agent won't reconstruct why something was left half-finished.
- **Don't leave a half-built abstraction "for later."** A helper used
  once gets inlined back; unused speculative generality is clutter.
- **Untracked files at session end are a smell.** Commit, delete, or move
  it under a tracked path — never leave it dangling.
- **Re-check state after committing and after pushing.** Automation is
  occasionally flaky; confirm local and remote actually agree.

**A lightweight end-of-session checklist**, worth running as a script or
a saved habit rather than trusting memory:

0. If you changed anything structural (shared config, a workflow, this
   file), run your structural/meta checks locally first — cheaper than
   waiting for the shared gate to catch it.
1. Memory surface closed: every bug has an issue, every issue you worked
   has a status comment, any AP you touched has its date bumped.
2. Run your rot checks — broken links, stale headers, expired windows —
   and act on what they find.
3. Working tree clean, branch actually merged, or say plainly why not.
4. State honestly, per change: committed, merged, or actually shipped and
   verified — and name what check verification is still waiting on.

---

## Bring Your Own Gates

This kit ships templates and an installer — not your chart tools, your
test runner, your linter, or your staleness checker, all of which depend
on your stack. Here's what each gate needs to *do*:

- **`{{TEST_RUNNER}}`** — the one command that runs your suite, used
  identically by every agent and by CI, so "tests pass" always means the
  same thing. Write down any collection gotcha explicitly (some runners
  silently drop tests given overlapping directory arguments).
- **`{{STALENESS_CHECK}}`** — flags any doc, AP, or header claiming to be
  current when the thing it describes has actually changed since.
- **`{{DOMAIN_CRITICAL_MARKER}}`** — on a large suite, tag the small
  subset whose failure means something wrong could reach a real user, and
  gate your critical path on that marker alone. This decouples "an
  unrelated flaky test failed" from "the thing that matters is broken."
  Mark sparingly — over-marking re-creates the coupling it prevents.
- **A structural/meta check** — a fast, dependency-free check of your
  repository's shape (does every module of a kind still implement what
  callers expect; is the chart internally consistent). Run it locally
  before every push, fast enough that skipping it is never tempting.
- **`{{METRICS_MODULE}}`** — reads real production data and reports the
  metric that actually matters. This is the referee for DONE, not a
  green test run.

If your agents run without direct database access, consider committing
the specific derived data they need into the repository, refreshed on a
schedule, under a clearly named `{{DATA_DIR}}`. That turns "reason about
production state" from "impossible" into "read a file" — treat that
directory as cargo, not clutter, and govern its size with a retention
policy rather than ad hoc deletion.

---

## Accessibility Is Non-Negotiable

Treat accessibility as a baseline on every surface, not a checklist item
for later. Two rules outrank visual preference every time:

- **Color is never the only signal.** Anything meaningful conveyed by
  color also needs text, shape, an icon, or position — a status or trend
  shown only in color is invisible to a colorblind reader or in
  grayscale. Ask "does this still make sense with the color removed?"
- **Typography stays dyslexia-friendly.** Left-aligned (never justified),
  generous line height, reasonably short lines, no long all-caps runs,
  plain words over dense jargon.

Beyond those two: a language attribute, a skip-to-content link, proper
landmark roles, an unskipped heading hierarchy, decorative markers hidden
from assistive tech, sufficient contrast, visible focus indicators,
respect for reduced-motion, and reliably tappable touch targets. Automate
what can be automated (contrast, heading structure, missing landmarks)
and run it on every new surface — don't rely on remembering to eyeball it.

---

## Closing Note

If you remember one thing: **you are a worker with no memory of your own,
operating inside a system whose memory lives entirely in what gets
written down.** Write down what you learn, search what's already written
down before you re-derive it, and keep this document as short as it can
honestly be — every word here is a tax on the next agent who has no
choice but to read it before doing anything else.
