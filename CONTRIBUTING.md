# Contributing

This kit is a method plus a small set of standalone tools, published so
other teams running AI coding agents against real repositories don't have
to re-derive the same lessons the hard way. Contributions are welcome —
especially from people who have actually run this in anger and found a gap.

## Before you open anything

- **Search first.** Check open and closed issues, and skim the relevant
  file in `docs/` — the reasoning behind a rule is usually written down
  next to the rule, and your proposed change may already be a known
  trade-off with a reason it's the way it is.
- **Small, focused changes over sweeping rewrites.** A pull request that
  changes one command file, one section of `CLAUDE.md`, or one tool is easy
  to review and easy to revert if it's wrong. A pull request that touches
  everything is neither.

## The house standards that apply to contributions

This kit practices what it preaches. Contributions are held to the same
bars the method itself argues for:

- **Plain English first, receipts underneath.** Explain what changed and why
  in a way a busy reviewer can understand in one pass. Put the detailed
  reasoning, examples, or edge cases below the summary, not instead of it.
- **A rule carries its own reasoning, or it gets deleted.** If you're adding
  a new principle, ritual step, or check, write down the failure mode it
  prevents — in plain terms a stranger to your team could evaluate, not a
  reference to an internal incident number nobody else can look up. "This
  exists because X went wrong in a way that cost Y" is a defensible rule.
  "Trust me, we needed this" is not, and will eventually get deleted by
  someone who doesn't remember why it's there.
- **Three states, not two, for anything that measures something.** A check,
  gate, or gauge should be able to report "clear," "problem found," or "I
  could not tell" — collapsing the third state into either of the first two
  is a bug, not a simplification. A tool that reports "fine" when it
  actually couldn't look is worse than no tool at all, because it gets
  trusted more than an honestly broken one.
- **No gate that cannot fail.** If you add an automated check, make sure it
  can actually catch the thing it claims to catch — write a test that
  deliberately breaks the invariant and confirm the check goes red on it.
  A check that always passes because it validates a fact that's true by
  construction is worse than no check, because it looks like coverage.
- **Judgment questions stay judgment questions.** Several of the review
  rituals in this kit deliberately require a written, human-authored answer
  instead of a green checkmark, because the question genuinely can't be
  mechanized honestly. Don't "fix" one of these by making it print a
  checkbox — that reintroduces the exact failure the rest of this list is
  trying to prevent.

## What will be accepted

- Bug fixes to the installer, or to the kit's own build and scrub checks,
  with a test that would have caught the bug.
- New or improved genericized command templates, provided every
  project-specific detail has been turned into a clearly named
  `{{PLACEHOLDER}}` or removed.
- Clarifications, corrections, or better examples in `docs/` — especially
  from people applying the method somewhere different from where it was
  built.
- New principles or ritual steps, provided they come with the plain-language
  reasoning described above and don't assume a specific vendor, CLI, or
  proprietary tool that most adopters won't have.

## What will not be accepted

- Anything that hardcodes a specific company's, product's, or client's name,
  branding, or business details into a template meant to be generic.
- New mechanized "gates" that print green/red without an accompanying test
  proving they can actually go red.
- Rewriting a judgment-only review question into an automated checkbox.
- Large, unrequested reformattings or rewrites bundled with unrelated
  substantive changes — split them into separate pull requests.
- Anything that adds a required external dependency, network call, or paid
  service to what is meant to be a small, low-dependency kit.

## How to propose a change

1. Open an issue describing the gap or problem before writing a large patch,
   unless the fix is small and obviously correct.
2. For small, obviously-correct fixes, just open the pull request.
3. Include, in the PR description: what changed, why (the failure mode it
   prevents or the gap it closes), and how you verified it.
4. Expect review to ask the same questions this kit asks of its own
   contributors — that consistency is the point.
