# The Orientation Kernel

Every AI worker you spawn reads a standing brief before it reads anything
else — the project-instructions file this kit ships as
`templates/CLAUDE.md`. This document covers what that brief costs, how to
measure the cost without lying to yourself, and a pattern for carrying the
same law at a fraction of the size without letting the small version drift
from the real one. It assumes you run more than one worker at a time; if
you don't yet, read `running-a-fleet.md` first, because most of the cost
below is a multiplication and your fleet is the multiplier.

## The brief is not an onboarding cost

Discard this intuition first: that a standing brief is something a worker
reads once, at the start, the way a new hire reads the handbook on day one.

It is not. A worker's context is re-read on every turn it takes, and the
brief sits resident in that context, so its cost is paid again at every
step. Worse, most harnesses inject the same brief into every subagent a
session spawns — a lead fanning out to 20 lanes pays for it 21 times.

The real cost is **(size × turns × workers)**, and a file-size check sees
only the first term. On one measured day, a single session spawned roughly
two dozen lanes, each loading a brief of about 28,000 tokens — near three
quarters of a million tokens of boot tax in one session, against task
prompts of five hundred to fifteen hundred tokens each. For your own
arithmetic: a kilobyte of instruction prose is on the order of two hundred
fifty tokens, times every worker that will ever boot on it.

**The trap this sets for a size check:** a ratchet on the brief's file size
measures the file once and never sees the multiplication, because the
multiplier lives in your harness's fan-out behaviour, not in the file. Put
per-worker payload times the workers a normal shift spawns on the
dashboard; file size alone will read green through a tripling of the fleet.

## Boot cost is a gauge, not a target

**Measure per audience, not once globally.** A builder lane, a recon lane,
another runtime and a human reading cold do not swallow the same payload;
one global number averages away the distinction that tells you where to cut.

**Two counters, and never let one wear the other's label.** A
character-based estimate (characters divided by four) is always available
and honest about being an estimate. A real tokenizer is more accurate and
often *unreachable* — its vocabulary table needs a download and a sandboxed
agent usually has no egress — and most libraries then fall back to the
estimate silently, publishing estimate numbers under the accurate counter's
name. Compare the label you asked for against the one you got; when they
differ report `cannot-measure` naming the pass that failed, with the
estimate beside it under its own label. Never 0, never a silent swap.

**Put the size on a ratchet.** Growth requires an explicit acknowledgement
beside the selection — a short reason naming what was added and why it
binds every worker rather than one kind of task. Shrink needs no sign-off.
That acknowledgement makes a bigger payload a signed decision, not a drift.

**The guardrail, because this number is easy to game.** A boot-cost number
is diagnostic: it informs a decision, it does not make one. A payload that
is small because it dropped a load-bearing rule is strictly worse than a
large one that kept it — the worker who hits the dropped failure mode pays
in a currency far more expensive than tokens, and nobody can trace it back.

Not hypothetical. On one build of the kernel below, five new rules were
added and each trimmed to its bolded slogan to stay under the size bar,
leaving a worker booting on a label instead of a rule — the imperative
without the clause that says what it means — while the gauge read green.
The fix was to restore every clause and raise the bar deliberately, in a
visible diff, under the same acknowledgement as the rule count. **When the
law and the bar collide, restore the law and move the bar where a reviewer
can see you move it.** Note what caused it: the size bar had no
acknowledgement mechanism of its own while the rule count did, and that
asymmetry is what pushed a worker toward trimming law. Build both alike.

## The kernel: a selection of pointers, never a copy

The naive way to cut boot cost is to hand-write a shorter onboarding
document per audience. That guarantees drift: several documents over
overlapping ground, edited by different sessions at different times, will
disagree within a few shifts, and a worker will act on the stale one.

The kernel pattern instead stores a small, machine-readable **selection of
pointers** into the brief you already have, and generates each audience's
view from that selection on demand. Per rule:

```yaml
- id: sync-before-you-start          # stable slug, never renamed
  band: "Branches and the shared tree"
  anchor: "Working Alongside Other Agents"  # an exact heading in the brief
  keep:                              # verbatim substrings under that heading
    - "Fetch and merge the default branch before you start work."
  record: "docs/incidents/late-merge-pain.md"  # ONE hop to the reasoning
  gate: "tools/check_branch_freshness"         # the mechanical check, or none
  audiences: [lead-session, builder-lane, other-runtime, human]
  covers: [standing-order/sync-first]          # the live orders it carries
```

**The generator emits the raw slice.** It locates each `keep` under its
`anchor` and copies the source bytes at those offsets, so
`brief[start:end] == rule.text` is literally true and is pinned by a test.
Be honest about what that buys: the selection holds a *verified* copy, not
an unverifiable retype. The guarantee is not "these words could never be
typed twice," it is "these words cannot diverge from the brief without the
check going red." Match whitespace-normalized; emit raw bytes.

**A `keep` that no longer matches is an error, not a skip.** A generator
that silently omits a rule whose text moved produces a smaller, greener,
quietly wrong kernel. A rewritten rule must turn the check red.

**Projections are filters of one rule list, never rewrites.** Each audience
gets the subset of rules tagged for it, rendered from the same emitted
text. The moment a projection can say something the others cannot, two
readers are being told different law and the drift problem is back.

**Keep the law surface fixed-size** — O(rules), never O(neighborhoods) or
O(customers). Enforce it mechanically: at most one structural neighborhood
may be named in the whole kernel, and it must be the universal entry point
every cold-booted worker starts from. No task-specific neighborhood, no
per-customer rule, no vertical — or the kernel grows with the repository.

**Ratchet the rule count, and pin the coverage number.** Growth needs a new
acknowledgement and a reason; shrink is free. Separately, assert that every
live standing order maps to at least one kernel rule, so compression can
never silently drop live law. Nobody may hand-edit that number to go green.

## Generated, never installed

"The generator works" and "workers actually boot on its output" are two
different decisions, and they need a deliberate step between them. It is
easy to build a smaller payload, verify it carefully, and wire it into the
boot path in the same breath — making the day you finish building it the
day every seat changes orientation at once, untested. A mistake in the
generator is a bug; a mistake in the install is a fleet-wide outage.

So generate the kernel beside the brief and leave the brief as what gets
injected. Until the install is earned, the kernel's value is narrower but
real: the gauge that tells you what the brief costs, the projections you
hand to another agent runtime or to a human who needs the law without the
neighborhoods, and the evidence toward the install decision itself. Treat
the install as a fan-out and canary it first, per `running-a-fleet.md`.

## What the checker must prove

A kernel with a weak checker is a second source of truth with a
reassurance attached. The check has to hold all of this:

- **Deterministic regeneration.** The same selection and brief produce
  byte-identical output every time — no wall clock, no version-control
  shell-out — so "up to date" is a diff you can run, not a claim.
- **Drift fails.** If regenerating now would produce different bytes than
  what is committed, the check is red.
- **A stale pointer fails.** A `keep` that no longer appears under its
  `anchor` is red, not skipped.
- **Every `record` and `gate` pointer resolves, in three states:** `clear`
  (the path, module or marker exists), `breach` (named and absent — fails
  the check), `cannot-measure` (an external reference a sandbox cannot
  resolve without egress). Report the third distinctly, never folded into
  `clear`, and do not gate on it: a check nobody can make pass is just red.
- **Environment-dependent facts stay out of the artifact.** Whether a local
  index happens to be present is a property of the clone, not the law.
  Resolve pointer state fresh at check time and keep it out of the generated
  file, so the artifact stays a pure function of brief plus selection.
- **Both branches are reachable.** Write one test that deliberately breaks
  a keep and confirms the check goes red, and one that confirms the pass
  branch is reachable at all. The first cut of this checker read its index
  in the wrong shape, so every pointer would have answered `cannot-measure`
  forever while looking well-behaved — a gate that cannot fail, wearing a
  three-state costume.

## What the measurement actually said

Swapping the brief for the kernel cut the **fixed** payload a worker loads
by roughly four fifths. But a worker also loads its task neighborhood — the
files and docs its assignment actually touches — and that material did not
move at all. Measured against fixed-plus-neighborhood, the boot cost a lane
genuinely pays fell by **under a fifth**.

Both numbers are true; quote the second. The first describes a payload
nobody boots on in isolation, and leading with it overstates the case for
an install that has not been earned. One more number, reported the same
way: a later revision added five rules and grew the kernel by about two
percent. That is growth, and it was recorded as growth under a new
acknowledgement — not absorbed quietly, not offset by trimming elsewhere.

## Building your own

The kit ships no generator; this is the contract for writing one.

1. **Name your audiences** — the ones you have, not the ones you might.
2. **Write the selection as pointers.** If you find yourself pasting prose
   into it, stop: that is the drift you are trying to prevent.
3. **Emit raw slices** and pin the substring property with a test.
4. **Ratchet the rule count and the payload size**, both with the same
   acknowledgement shape, and pin the standing-order coverage number.
5. **Resolve every pointer in three states** on `--check`, reporting the
   third distinctly and not gating on it.
6. **Write the red test before the green one.** A gate nobody has watched
   fail is not yet a gate.
7. **Do not install it in the same change that builds it.**

The command an adopter writes — call it `{{KERNEL_GEN_CMD}}` in your brief
and rituals — wants three modes:

```
{{KERNEL_GEN_CMD}}            # generate the kernel and its projections
{{KERNEL_GEN_CMD}} --check    # verify only; writes nothing; non-zero exit
{{KERNEL_GEN_CMD}} --json     # machine-readable kernel on stdout
```

`--check` is what runs in your merge gate. Generation is what a human runs
deliberately, reads the diff of, and commits.
