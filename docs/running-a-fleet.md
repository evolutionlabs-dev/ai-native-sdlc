# Running a Fleet

This guide is the companion to the `fleet` module. The rules themselves
install to `docs/ai-native-sdlc/modules/fleet.md` when you run
`./install.sh <repo> --with fleet` (in the kit they are
`templates/modules/fleet/brief.md`). This page explains them and the
measurements behind them. You need the module when you run more than a
couple of lanes at once, or when agent time is a real cost.

Running one AI agent is a conversation. Running six at once is an
operation, with a cost structure most teams discover by accident. This
page is the method for running it on purpose: which model sits in which
seat, how a coordinator is chartered, how review moves down a tier, how
work gets through the merge step, and the habits that decide what a
fleet costs. It rests on one measurement, so that comes first.

## The bill is re-read context times turns

**Layer:** capability (re-measure each model generation)

Two sessions were compared on the same day. One was a single-thread,
read-only inspection on the strongest model: no building, no commits.
The other was a coordinator running six lanes in parallel, with real
edits, verification and commits. They cost the same. The six-lane
session wrote more output and ran six times the concurrent work. The one
number that moved was cached context read back, which more than doubled.

So: output is a rounding error. The bill is the resident context a
worker re-reads, times the number of turns it takes. One long, careful
answer costs little extra. Ten short answers, each re-reading the same
context, cost about ten times one.

Every rule below is either **allocation** (buy expensive judgment only
where a wrong call is expensive) or **turn reduction** (make a model look
at its own context fewer times). Re-measure this law when models or
pricing models change; it is a fact about today's systems, not about AI.

## The seat sets the model, not the workload

**Layer:** capability (re-measure each model generation)

Ask of each seat: what does a wrong call here cost? Two kinds of seat,
and the answer sets the tier.

**The coordinator** holds the human dialogue: decisions, approvals, the
sentences a person will act on. It also plans a batch, spawns lanes,
verifies what comes back, admits work through the merge step and writes
the digest. A wrong call costs trust, the human's time, or a bad commit.
It runs the strongest model available, however little text it writes.

**The lanes** read, search, edit and run tests. Lanes never talk to the
human; they report to the coordinator, which decides what goes up. Size
each lane by the cost of its own wrong call. A pure read, whose answer
is a list, runs the cheapest model. A recon read that judges what is
true runs a middle tier. Anything that edits runs the strongest tier,
because a wrong edit lands in the coordinator's commit. There are many
lanes, so their unit cost matters most.

This is an insurance rule, not a thrift rule. A fleet with one tier in
every seat overpays for searches or underpays for the sentence a human
will trust. The per-lane table is in the `lane` routine
(`.claude/commands/lane.md`).

## A fresh seat before compaction, not after

**Layer:** contract (its premise is an invariant: AI forgets within a conversation)

A long-lived session pays twice. Its history grows, and every turn
re-reads all of it. Then, when the context fills, the tool compacts it:
the session keeps going on a summary, loses detail without noticing, and
acts with the same confidence as before.

So a coordinator starts its successor before its first compaction, not
after. The outgoing seat writes a hand-off on the record, the successor
reads in from the record, and an exam graded against the record (not
against the outgoing seat's memory) decides when the hand-off is done.
If a seat does compact, it re-certifies from source before any action it
cannot undo. The `succession` routine, in the `succession` module, has
the steps.

A written rule to do this is not enough. Every coordinator seat in one
long run broke it, each meaning to comply and each overtaken by the work
in front of it. Give the rule a mechanical trigger, such as a hook that
checks for a hand-off before the session continues past its first
compaction.

## What a charter contains, and why

**Layer:** contract

A coordinator that starts with a vague mandate spends its first turns
rediscovering what the previous seat already knew. A charter prevents that.
The skeleton is the `coordinator` routine (`.claude/commands/coordinator.md`).
Each part has a reason:

- **The seat, and the dialogue it holds.** The coordinator holds the
  human dialogue; lanes never talk to the human. One voice means the
  human gets one account of the fleet, not six that disagree.
- **The order, quoted exactly.** Paraphrase is where drift enters.
- **A narrow boot.** Sync, branch, read the lane skeleton once, read only
  the newest slice of the tracking record.
- **Hard lines, stated once**, for the coordinator and every lane. A rule
  repeated per lane gets repeated wrong.
- **Lanes named one by one.** Each with its model tier, its owned files,
  the files it must leave alone, and its own pinned tests.
- **Readiness judged one level up.** The lane that produced the work is
  the wrong party to certify it.
- **One landing, one fixed shape**, then the lane stops.
- **The push rule.** The coordinator pushes on green; the stop classes
  wait for a human (`getting-started.md`, "Who pushes").
- **The model.** The coordinator names its own tier, the strongest, and
  each lane's tier.

## The merge step is the bottleneck

**Layer:** contract (designed; measure your own canary)

Only the merge step is serial: push, wait for the verdict, land. Put
every change through one coordinator and that seat becomes the funnel.
In one fleet, finished lanes waited in line while a single seat landed
about one batch an hour.

The fix is an express lane: lanes commit to their own branches, and the
coordinator verifies each commit and sends it through the normal gates,
at most three in flight. Never express: the five stop classes, plus flag
flips, database migrations and new public copy. It is designed, not
measured, so canary it. The canonical write-up is the `coordinator`
routine (`.claude/commands/coordinator.md`).

## Keep the fleet small enough to see

**Layer:** contract

**Archive finished lanes.** With twenty or more live, the coordinator
spends more turns reading status than admitting work.

**Heavy suites take turns.** Several full test suites on one machine can
run it out of memory, and the killed runs read as test failures. Use a
shared lock.

**Say what is pre-approved.** A lane blocked on a permission prompt
nobody can see stalls in silence. Every lane prompt names what it may do
without asking.

**Stop cleanly at a usage cap.** When a usage cap approaches, each lane
commits its work in progress to its own branch and stops; a script with
no model in it pushes only what reads green; a resume is scheduled.

## Recon is evidence, not a finding

**Layer:** contract (its premise is an invariant: AI can confabulate fluently)

A charter drawn from the coordinator's memory inherits every place that
memory is stale, so a cheap recon lane looks first. But a model can state
a wrong conclusion fluently. One recon pass read a check that
deliberately re-derives its value from source and called it duplicated
logic to trim. Handed straight to a builder, that would have deleted the
property that made the check independent. Read behind every recon
conclusion to what it actually observed.

## The record is the channel

**Layer:** contract (its premise is an invariant: memory lives outside the worker)

Check in once per expected landing, never by polling. A short digest is
the wake signal. And use the durable record as the channel: a live
message between sessions can simply fail to arrive, while the same
report posted on the tracking record is there the next time anything
looks. A channel that lives only as long as one process is not a channel.
Write every decision about what happens next back onto the record.

## Moving the check down a tier

**Layer:** contract

Once the cheapest models write the code, the top seat cannot review
every diff without spending the scarcity the scheme depends on. So a
checklist moves down, running as its own lane. Two properties make it
work.

**It reads the diff, not the report.** A report is written by the party
being graded. A reader of the diff can find what the report never
mentioned. Review by an independent seat beats self-review, because a
model grading its own work shares its own blind spots.

**Its failure modes can be listed in advance.** A cheap worker's usual
mistakes are a short list: a gauge that turns "could not check" into
"fine"; a local copy of a tool that already exists; a build that never
asked what the system already knew. Review is more delegable than
authorship whenever its failure modes are enumerable. The questions are
in the `manager-pre-push-review` routine, in the `quality` module.

The review reports in three states: clear (naming the command and its
result), breach (naming the file and line), or **cannot-measure**, in
that word. A checklist that only knows pass and fail answers pass on the
day it cannot look. And a green checklist covers only the failures someone
thought to list. Keep a verifying seat above it.

## The turn-reduction laws

**Layer:** capability (re-measure each model generation)

1. **Wait inside one command.** Loop inside a single shell call (sleep,
   check, sleep) and return once. Each "still waiting" turn re-reads
   everything to report "not yet".
2. **Report once.** One message, fixed shape, numbers first. A monitor
   that finds nothing stays silent.
3. **Batch independent calls.** Two calls in one turn cost one re-read.
4. **Keep reports small.** A report the reader can act on without a
   follow-up question saves a round trip.
5. **Keep the boot payload small.** It is re-read every turn by every
   worker. See `orientation-kernel.md`.
6. **Read slices, name fields; use the cheapest model that can answer.**
   Line ranges, explicit field lists, small pages. Never put an
   expensive model on work whose answer is a list.

## Cost is a lens, not a stop

**Layer:** contract (its premise is an invariant: Goodhart's law)

Read spend to learn where effort goes; never make it a target the fleet
must hit. A spend number turned into a stop is Goodhart's law: the fleet
cuts verification first, because verification is the work that looks
optional. Read as a lens, a month of compute records showed a large share
going to the same suite run twice, once before merge and once after: a
reliability finding, not a bill.

## Pick the platform by measured peak memory

**Layer:** contract

Size the machine from a measured peak, not a guess. One heavy job was
planned for standard hosted runners until its measured peak memory showed
they could not hold it. And when a limit seems to bind, ask who set it:
a larger machine was one setting away for days while the team worked
around the limit.

## What this costs, and what is not measured

**Coordination is real work.** Someone plans the lane split, draws
disjoint ownership, verifies each report and holds the commit decision.
That is where the coordinator's spend goes, and it is the price of a
fleet's throughput.

**The defect rate has not been measured.** The cost finding justifies
the turn-reduction laws on its own. It says nothing about mistakes.
Whether tiered seats make fewer, the same or more errors than one model
in every seat is unknown. Say so when you adopt this, and do not let a
cost result imply a quality result.
