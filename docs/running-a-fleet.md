# Running a Fleet

Running one AI coding agent is a conversation. Running six at once is an
operation, and it has a cost structure most teams discover by accident —
usually from an invoice. This is the method for running that operation
deliberately: which model belongs in which seat, how a mid-tier
coordinator gets spawned and chartered, how review gets delegated without
spending the scarcest seat in the building on it, and the mechanical
habits that decide what a fleet costs. It rests on one measurement, so
that goes first.

## The number underneath everything else

On one measured day, two sessions were compared side by side. The first
was a single-thread, read-only inspection session on the strongest
available model — no building, no commits. The second was a coordinating
session running six lanes in parallel: real edits, real verification,
real commits staged across a fleet. **They cost the same, to the cent.**
The six-lane session produced more than half again as much output text
and coordinated six times the concurrent work. The one variable that
actually moved was cache-read volume, which more than doubled.

The conclusion is not subtle once the two numbers sit next to each other:
**output is a rounding error; the bill is resident context re-read,
multiplied by how many times a worker returns to the model.** A worker
that writes one long, careful answer pays almost nothing extra for the
length. A worker that writes ten short answers, each re-reading the same
accumulated context to produce it, pays roughly ten times what one turn
would have cost — however terse each answer was.

Every rule below is one of two kinds: an **allocation** rule (buy
expensive judgment only where a wrong judgment is expensive) or a
**turn-reduction** rule (stop making a model look at its own context so
many times).

## The seat sets the model, not the workload

The right question for any seat is not "how much work happens here" but
**"what does a wrong call in this seat cost?"** Three seats, three
answers.

**The top thread** faces the human directly: decisions, approvals,
judgment calls a person will act on. A wrong call here costs something
that has nothing to do with computation — trust, a wasted approval, a
human's time re-deriving what the thread should have gotten right. That
seat runs the strongest model available regardless of how little text it
produces. It can spend a session writing three sentences and be worth
every token, because those are the sentences a person builds a decision
on.

**The mid tier** is the quarterbacks, one per working shift: plan a batch
of work, spawn the workers, verify what comes back, write the digest that
goes up. A wrong call here is expensive too, but differently — it shows
up in what gets committed, not in what gets decided. This tier runs a
strong model, just not the one reserved for the human-facing seat. It
reasons about disjoint file ownership, judges whether a report can be
trusted, and holds a commit decision: real judgment, but not judgment a
person acts on directly.

**The lanes** do the reads, greps, edits and test runs. A wrong grep
costs nothing; you re-run it. A lane that misreads a file and reports the
wrong line number costs one verification cycle at the tier above, which
is cheap, because verification is exactly that tier's job. Lanes run the
cheapest model that can hold the task — and there are far more of them
than of the other two tiers, which is why their unit cost matters more
than their individual judgment quality. The quarterback's verification
step buys back the difference.

Framed this way the rule stops being "spend less" and becomes an
**insurance principle**: buy expensive judgment only where a wrong
judgment is expensive, and buy volume everywhere else. A fleet that puts
the same tier in every seat is either overpaying for greps or underpaying
for the sentence a human will trust. The per-lane version of this table
is in `../templates/.claude/commands/lane.md`.

## The mid tier is a fresh session every shift

A quarterback is not merely a cheaper model than the top thread; it is an
**entirely new session, every shift** — never resumed, never carried
forward. That is a cost control, not hygiene. A long-lived orchestrator
accumulates conversational history, and every turn re-reads that whole
history before it can act, so its cost grows with its own tenure,
independent of the work in front of it. Worse, unlike a boot payload,
nobody is measuring that accumulation or putting it on a ratchet. A fresh
session bounds the resident context a quarterback carries to what the
shift actually needs: the same lever as every turn-reduction rule below,
applied to session lifetime instead of message count. Give each
quarterback a fresh container for the same reason.

## What a charter contains, and why each element is in it

A fresh mid-tier session that starts with a vague mandate spends its
first several turns rediscovering what the tier above already knew. A
charter skips that. The paste-ready skeleton is
`../templates/.claude/commands/sub-qb.md`; this is what each part is *for*.

- **The seat, and who it never addresses.** A quarterback never speaks to
  the human directly — that line belongs to the top thread alone. One
  that starts improvising status updates toward a person has quietly
  promoted itself into a seat it was not given, without the judgment
  overhead that seat is supposed to carry.
- **The order, verbatim.** Quoted exactly, never paraphrased. Paraphrase
  is where drift enters; a human's actual words in the charter are the
  one artifact nobody downstream can silently reinterpret. Under any
  standing constraint on what work is permitted, each item names the
  policy door it passes through, rather than leaving a mid-tier session
  to argue that out later under time pressure.
- **A deliberately narrow boot.** Sync, branch, read the lane skeleton
  once, read only the newest slice of the record coordinating the work —
  never its whole history.
- **Hard lines, stated exactly once**, for the quarterback and every lane
  it spawns. A rule repeated per-lane eventually gets repeated wrong.
- **Lanes named individually, not as a class.** Each with its tier, its
  owned files, and the files other live lanes hold that it must leave
  alone. Each scoped to its own pinned tests: a merge gate run against a
  tree several lanes are editing means nothing, green or red. The
  quarterback runs that gate once, itself, on a quiet tree.
- **Who calls the work finished.** The quarterback judges readiness,
  never the lane — the worker that just produced something is the wrong
  party to certify it. Verification belongs one level above the work.
- **One landing, one fixed shape**, and then the lane stops.
- **The push as a separate word**, held by whoever has release authority
  and relayed down when it comes — never assumed because work looks done.

## The lead's half

**Recon first, and treat recon as fallible evidence.** A charter drawn
from the orchestrator's memory of the codebase inherits every place that
memory is stale, so a cheap recon lane looks first. But a recon lane's
conclusion is evidence, not a finding. A worked example worth carrying: a
recon pass read a validation step that deliberately re-derives its check
from source rather than trusting a stored copy, and reported it as
duplicated logic worth trimming. Handed straight into a charter, that
would have told a builder to delete the re-derivation and hardcode the
value it was recomputing — removing the exact property that made the
check independent of the thing it checks, and leaving a decoration that
always passes. Read behind a recon lane's conclusion to what it actually
observed, every time.

**One scheduled check-in per expected landing, never a poll**, with a
short digest as the wake signal. Polling a fleet spends the most
expensive attention in the building to learn "not yet."

**Use the durable record as the channel.** On the day this was written
down, a live cross-session channel meant to relay a finished
quarterback's digest back to its spawning session simply did not resolve
— the message never arrived — while the identical report, posted as a
comment on the tracking record, was sitting there the next time anything
looked. A channel that works only while a particular process stays alive
is not a channel; a record that outlives any one container is. Write
every decision about what happens next back onto that record, in the
human's own words where one was given.

## Moving the check down a tier, too

Tiering has a cost the sections above don't name: once the cheapest
models are the ones touching the code, the workers writing the code are
the least capable ones in the building. The naive fix is to have the top
seat review every diff — but its scarcity is the premise of the whole
scheme, and spending it on line-by-line review spends away the thing that
made tiering worth doing. So the check moves the other way: a checklist
travels **down** to where the work is, running as its own lane. Two
properties make it work.

**It reads the diff, not the report.** A lane grading another lane's
report is grading a summary written by the party being graded — that asks
an author to disclose its own mistakes and calls it review. A lane
reading the actual diff can find what the report never mentioned,
including the omission a self-report structurally cannot produce, because
it does not know it is an omission.

**Its failure modes are enumerable in advance.** The recurring mistakes
of a cheap worker are a short, nameable list: an instrument that
collapses "I could not check" into "everything is fine"; a worker that
forks a local copy of a capability that already exists one import away; a
build that never asked what the system already knew about the thing it
was building. None need deep judgment to spot — they need the same
handful of questions asked of every diff, reliably, including on the day
it is inconvenient. **Review is more delegable than authorship whenever
its failure modes are enumerable.** The written questions are in
`../templates/.claude/commands/manager-pre-push-review.md`.

A review is itself a gauge, so it reports in three states: a pass names
the command it ran and what that command returned; a failure names the
file and the line; and where a check genuinely could not run, the lane
says **unmeasured**, in that word — because a checklist that only answers
pass or fail will, on the day it cannot look, answer pass by default.

Be honest about what a green checklist buys: coverage of the failures
someone already thought to enumerate, and structural blindness to a new
one. An all-clear is evidence the known traps were avoided, not evidence
the work is correct. That is the case for keeping a verifying tier above
the checklist instead of treating green as a substitute for it.

## The turn-reduction laws

Six rules, all the same lever applied at different points.

1. **Wait inside one command.** A worker waiting on something slow loops
   inside a single shell call — sleep, check, sleep, check — and returns
   once, when the condition is true. The wrong version looks harmless:
   "still waiting, will check again," ten times. Each is a full turn, and
   a full turn re-reads everything that worker carries to report the same
   fact: not yet. Generalized: an event should wake a worker; a worker
   should never keep tapping the door to ask whether it has arrived.
2. **Report once.** One message, when the work is done, fixed shape,
   numbers first — not a progress update followed by a real answer, and a
   monitor that finds nothing stays silent. This compounds: a coordinator
   running six workers who each send three interim updates is reading
   eighteen reports, and re-reading its own accumulated context at every
   one of them to decide whether to act.
3. **Batch independent calls.** Two tool calls that do not depend on each
   other, issued in the same turn, cost one context re-read instead of
   two — rule 1 applied inside a turn rather than across a sequence.
4. **Keep reports small.** A report a reader can act on without a
   follow-up question avoids a whole round trip, which is where the money
   is. A fixed shape earns its keep the same way: a reader who knows
   where the number lives does not parse prose to extract it.
5. **Keep the boot payload small.** Every turn re-reads not just the
   conversation so far but whatever operating context the worker loaded
   at boot, so a large boot payload is paid again on every turn, by every
   worker, forever. Give a fleet one short paragraph and a pointer: see
   `orientation-kernel.md` for how to measure that payload, put it on a
   ratchet, and generate per-audience views instead of hand-writing three
   that drift apart.
6. **Read slices, name fields; use the cheapest model that can answer.**
   Line-ranged reads instead of whole files, explicit field lists and
   small page sizes on any API tool, a narrow query into a large
   reference document instead of the document itself. And never spawn a
   lane on an expensive tier for work whose answer is a list.

## What this costs, and what is still unmeasured

**Coordinator overhead is real.** Running a fleet this way costs a
shift's worth of orchestration a single continuous worker would not pay:
someone plans the lane split, writes disjoint ownership boundaries so two
workers never edit one file, verifies each lane's report before trusting
it, and holds the commit decision rather than delegating it downward. A
quarterback that verifies rather than trusts is doing real work, and that
work is where the mid tier's spend goes. The method trades a worker's
individual autonomy for a fleet's aggregate throughput, and the
coordinator cost rides along with the trade.

**The defect-rate question is open.** The cost finding is real and
justifies the turn-reduction disciplines on its own terms. It says
nothing about defect rates. Whether tiering judgment to the cost of a
wrong call — rather than running every seat on one model — produces
*fewer mistakes in the work itself* has not been measured. The tiered
structure could be cheaper and exactly as reliable, or cheaper and
slightly worse, or cheaper and slightly better because a quarterback that
must explicitly verify a cheaper lane's output catches things a single
self-trusting worker would have waved through. Any of those would be a
real finding; none of them is this one. **Say "unmeasured" when you adopt
this**, rather than letting a cost result quietly imply a quality result.
