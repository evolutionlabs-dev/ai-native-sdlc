# The Orientation Kernel

Every worker you spawn reads the standing brief (`AGENTS.md`) before
anything else. This page covers what that costs, how to measure it
honestly, and a pattern for carrying the same law at a fraction of the
size without the small version drifting from the real one. It assumes
you run more than one worker; if not, read `running-a-fleet.md` first,
because most of the cost is a multiplication and the fleet is the
multiplier.

## The brief is not an onboarding cost

**Layer:** capability (re-measure each model generation)

A brief is not read once, like a handbook on day one. It sits in the
worker's context and is re-read on every turn. Most tools also inject it
into every subagent, so a session that fans out to twenty lanes pays for
it twenty-one times.

The real cost is **size × turns × workers**. A file-size check sees only
the first term. On one measured day, a single session spawned about two
dozen lanes, each loading a brief of tens of thousands of tokens, against
task prompts of a few hundred to a couple of thousand. The brief was most
of what the fleet read.

So put per-worker payload times a normal shift's worker count on the
dashboard. File size alone reads green through a tripling of the fleet.

## Boot cost is a gauge, not a target

**Layer:** contract (its premise is an invariant: Goodhart's law)

**Measure per audience.** A builder lane, a recon lane, another agent
tool and a human reading cold do not load the same payload. One global
number hides where to cut. With the kit's core and modules, a seat's
payload is the core `AGENTS.md` plus whichever module briefs it is told
to read; measure that set, not the core alone.

**Never let one counter wear another's label.** Every count names the
counter that made it. If the counter you got is not the one you asked
for, report `cannot-measure`, name the step that failed, and show the
other count beside it under its own label. Never 0, never a silent swap.

**The number informs; it does not decide.** A payload that is small
because it dropped a load-bearing rule is worse than a large one that
kept it. The worker who hits the dropped failure pays in something far
dearer than tokens, and nobody can trace it back.

That happened. On one build, five new rules were each trimmed to a
bolded slogan to fit under a size bar. Workers booted on labels without
the clauses that said what they meant, and the gauge read green. The fix
was to restore every clause. **When the law and the bar collide, restore
the law.**

### Today's counters

**Layer:** binding

Two counters exist today. A character estimate (characters divided by
four) is always available. A real tokenizer is more accurate and often
unreachable from a sandbox, and many libraries then fall back to the
estimate silently, under the accurate counter's name. So check which
counter actually ran before you print its label. Swap either tool
freely; the labelling rule above stays.

## The size gate is derived, not typed

**Layer:** contract (its premise is an invariant: Goodhart's law)

The incident above had a deeper cause: the bar was a number someone had
typed. A typed bar invites the move that makes red go green: trim the
law, or edit the number. A worker under pressure to finish will do one of
the two and not see it as cheating.

So derive the bar. The tool measures the current payload and writes it
to a committed baseline. Growth is allowed only with an acknowledgement
beside the selection: a short reason naming what was added and why it
binds every worker. The bar is the baseline plus acknowledged growth,
computed by the tool. Shrinking needs no sign-off and lowers the baseline.

Nobody types a bar, and nobody edits a computed one to go green. The
same holds for the rule count and for every other governor: derive it
from measurement, or re-date it with the missing measurement named.

The kit's own core-size gate (10 KB or less, 6 placeholders or
fewer) is a typed number, and it carries exactly this risk. It is a
scope limit on what may enter the core, not a payload bar. When it goes
red, move a rule that is neither an invariant nor needed for push on
green into a module. Never trim an invariant's clause to fit.

## The kernel: a selection of pointers, never a copy

**Layer:** contract

Hand-writing a shorter brief per audience guarantees drift. Several
documents over the same ground, edited by different sessions, disagree
within days, and a worker acts on the stale one.

The kernel stores a small, machine-readable **selection of pointers**
into the brief you already have, and generates each audience's view from
it. Per rule:

```yaml
- id: one-branch-per-agent           # stable slug, never renamed
  band: "Branches and the shared tree"
  anchor: "Many Agents, One Tree"     # an exact heading in AGENTS.md or a module brief
  keep:                               # verbatim substrings under that heading
    - "One uniquely named branch per agent."
  record: "docs/decisions/branch-per-agent.md"  # one hop to the reasoning
  gate: "tools/check_branch_names"              # the mechanical check, or none
  audiences: [coordinator, builder-lane, other-tool, human]
  covers: [standing-order/branch-per-agent]     # the live orders it carries
```

**The generator emits the raw slice.** It finds each `keep` under its
`anchor` and copies the source bytes, so `brief[start:end] == rule.text`
holds and is pinned by a test. Match on normalized whitespace; emit raw
bytes. The guarantee is not that the words cannot be typed twice. It is
that they cannot diverge from the brief without the check going red.

**A `keep` that no longer matches is an error, not a skip.** A generator
that drops a moved rule produces a smaller, greener, wrong kernel.

**Projections filter one rule list; they never rewrite it.** Once one
audience's view can say something another's cannot, two readers are told
different law.

**The law surface is fixed-size**: it grows with the number of rules,
never with neighborhoods or customers. At most one structural
neighborhood appears in the kernel, the universal entry point.

**Pin coverage.** Assert that every live standing order maps to at least
one kernel rule, so compression cannot drop live law.

## Generated, never installed

**Layer:** contract

"The generator works" and "workers boot on its output" are two decisions.
Build, verify and wire the kernel into the boot path in one change, and
the day it is finished is the day every seat changes at once, untested.
A generator bug is a bug; an install bug is a fleet-wide outage.

So generate the kernel beside the brief and keep injecting the brief.
Until the install is earned, the kernel still pays: it is the gauge of
what the brief costs, the view you hand to another tool or a human who
needs the law without the neighborhoods, and the evidence for the install
decision. Treat the install as a fan-out and canary it first.

## What the checker must prove

**Layer:** contract

A kernel with a weak checker is a second source of truth with a
reassurance attached. The check holds all of this:

- **Deterministic output.** Same selection and brief, byte-identical
  result. No wall clock, no version-control calls.
- **Drift fails.** If regenerating would change the committed bytes, red.
- **A stale pointer fails.** A `keep` missing from its `anchor` is red.
- **Pointers resolve in three states.** `clear` (it exists), `breach`
  (named and absent, fails), `cannot-measure` (an external reference the
  sandbox cannot reach). Report the third on its own, never folded into
  `clear`, and do not gate on it.
- **Environment facts stay out.** Whether a local index is present is a
  property of the clone, not the law. Resolve it at check time and keep
  it out of the artifact.
- **Both branches are reachable.** One test breaks a `keep` and sees red;
  one sees green. A first cut of this checker read its index in the wrong
  shape, so every pointer would have answered `cannot-measure` forever: a
  gate that could not fail, wearing three states.

## What the measurement said

Swapping the brief for the kernel cut the **fixed** payload by about four
fifths. But a worker also loads its task neighborhood, and that did not
move. Measured against fixed plus neighborhood, the boot cost a lane
actually pays fell by **under a fifth**.

Both are true; quote the second. The first describes a payload nobody
boots on alone. A later revision added five rules and grew the kernel by
about two percent, recorded as growth under a new acknowledgement, not
offset by trimming elsewhere.

## Building your own

The kit ships no generator. This is the contract.

1. **Name your audiences**, the ones you have.
2. **Write the selection as pointers.** If you are pasting prose into it,
   stop: that is the drift you are preventing.
3. **Emit raw slices** and pin the substring property with a test.
4. **Derive the bars** for payload size and rule count from a committed
   baseline plus acknowledgements. Pin standing-order coverage.
5. **Resolve pointers in three states** on `--check`.
6. **Write the red test before the green one.** A gate nobody has seen
   fail is not yet a gate.
7. **Do not install it in the change that builds it.**

Call the command `{{KERNEL_GEN_CMD}}` in your brief and routines. Three
modes:

```
{{KERNEL_GEN_CMD}}            # generate the kernel, its projections and baseline
{{KERNEL_GEN_CMD}} --check    # verify only; writes nothing; non-zero on red
{{KERNEL_GEN_CMD}} --json     # machine-readable kernel on stdout
```

`--check` runs in the merge gate. Generation is run deliberately by a
person or the coordinator, and its diff is read before it is committed.
