# Reading the Layers

Every rule in this kit carries one line under its heading:
`**Layer:** invariant`, `contract`, `binding`, or
`capability (re-measure each model generation)`. The label tells you how
much of the rule to keep, what you may swap, and when to check it again.

## The four labels

**Invariant.** True of any fleet of stateless AI workers, because of what
AI is today. Three facts carry every invariant in the kit:

- **It forgets.** Between conversations, and also inside one, when the
  context is compacted. It does not notice the loss and keeps going with
  the same confidence.
- **It keeps moving forward.** A worker's disposition is to finish the
  task in front of it. A rule that depends on it remembering to stop and
  do something else loses to that pull.
- **It can confabulate fluently.** A wrong cause, a wrong count or a
  "nothing found" from a blind instrument reads exactly like a right one.

**Contract.** What any team must provide, whatever its tools. A contract
names an outcome ("a hand-off is graded against the record"), not a
product.

**Binding.** Today's tool for meeting a contract: an issue tracker, a
hook, a branch naming scheme, a CI service. Swap it freely, as long as
the contract still holds.

**Capability.** An assumption about current models: how they are billed,
how much context they hold, which tier can do which job. True today, and
it may not be true next year. Re-measure it each model generation.

## Why the split matters

| Layer | Keep | Swap | Re-measure |
|---|---|---|---|
| invariant | always, in every overlay | never | only on evidence that AI changed |
| contract | the outcome | the way you meet it | when your team or product changes |
| binding | while it works | any time | when the tool changes |
| capability | while the numbers hold | when they stop holding | every model generation |

Without the labels, a team adopting the kit has two bad options: take
every rule as law and carry dead weight from someone else's tools, or
treat every rule as advice and drop the ones that were paid for. The
label says which rules are load-bearing for everyone and which are one
team's furniture.

## How an invariant changes

An invariant changes only on evidence that AI itself changed. Never by
preference, never because a rule is inconvenient, never because a team
is tired of following it.

Evidence looks like this: a new model generation, tested on the failure
the invariant names, no longer shows it. For example, a worker that
compacts, is examined against the record, and passes without having been
re-briefed, across many trials. Until there is evidence of that kind,
the invariant stands.

Two corollaries:

- **When every seat breaks a rule, the rule is mis-designed, not the
  seats.** The fix is a mechanical check, not a softer label. Breakage is
  evidence about the rule's design, not about AI's nature.
- **If you cannot justify an invariant in one line from forgetting,
  forward motion or confabulation, it is a contract.** Label it so.

## Every invariant the kit claims

| Invariant | Why, from AI's nature |
|---|---|
| Memory lives outside the worker. | It forgets between conversations and, at compaction, within one. |
| A search that returns nothing proves nothing; back it with a lexical search. | A blind instrument's "nothing" reads like a real one. |
| Gauges have three states: clear, breach, cannot-measure. "Could not look" never renders as "nothing found". | Confabulation: an instrument that cannot see reports clear unless told otherwise. |
| Only a clear verdict may write to the record. On refusal, keep the prior state and go loud. | A blind reading banked by a writer becomes fact for every later worker, who cannot know it was blind. |
| A measure that becomes a target stops measuring. Derive every governor; never type one. | Forward motion: a worker driven to finish moves a typed number to go green. |
| The alarm is often the bug. An alarm that is always red is never read. | Fluent wrong causes: a broken instrument produces a confident wrong signal. |
| Measure before you diagnose; check whether the instrument changed before reading a step. | A plausible wrong cause is easy to generate and hard to tell from a right one. |
| Study to the test: read what the check actually checks. | Forward motion toward a green result, not toward the outcome the check stands for. |
| Canary before fan-out, including your own refactors. | Confident errors scale: one wrong assumption copied N times is N failures. |
| Nothing stays stuck: every queue item has an owner, a terminal rule and a window. | It forgets: an item nobody is reminded of is gone. |
| Append, never rewrite. | The next worker is stateless; a rewrite destroys the evidence it needs. |
| A rule carried by memory loses to forward motion; only a mechanical check holds. | Forward motion, plus forgetting at compaction. |
| A gate that cannot fail is worse than none; judgment questions stay judgment. | A green that cannot go red is a confident claim with nothing behind it. |
| A report is evidence, not proof. | Confabulation: a fluent summary can describe work that did not happen. |
| Cost is a lens, not a stop. | Goodhart applied to spend: the fleet cuts verification first. |

## Contracts with an invariant premise

Some rules are contracts built on an invariant. The premise cannot be
dropped; the rule built on it can be redesigned.

**Successor before first compaction.** Contract. Its premise is the
invariant that AI forgets within a conversation. A team may meet it with
a successor seat, a re-certification exam after compaction, a hook that
forces the hand-off, or something better. It may not pretend compaction
is harmless.

Others in the same shape: hand-offs graded against the record (premise:
forgetting); independent review beats self-review (premise: a model
grading its own work shares its blind spots); never hand-start an
existing record-writing job to test a fix (premise: append, never
rewrite).

## Capabilities to re-measure

Re-run these each model generation, and change the rule if the number
moved:

- the cost law: the bill is re-read context times turns;
- seat sizing: which tier can hold which job;
- the turn-reduction laws;
- boot cost per worker, and when compaction starts.
