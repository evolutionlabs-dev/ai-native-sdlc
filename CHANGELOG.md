# Changelog

What each release of the AI-Native SDLC Kit added, changed, or deliberately
withheld — and why. The "why" is the part worth keeping: every rule in this
kit is meant to carry its own reasoning, and so is every release decision.

## 2.0.0

**Folds in what a real fleet learned about cost and coordination.** The
1.0 kit taught a single team of agents how to share memory and ship
honestly. Running many agents at once turned out to have its own law, and
2.0 writes it down.

Added:

- `docs/running-a-fleet.md` — three model tiers sized to the cost of a
  wrong call in each seat; a fresh mid-tier session every shift; what a
  sub-quarterback charter contains; the review lane that reads the diff,
  not the report; and the turn-reduction laws, grounded in a measured
  finding: on one day a six-lane build session and a single-thread
  read-only patrol cost the same to the cent, because re-read context times
  turn count — not output — is the bill.
- `docs/orientation-kernel.md` — the standing brief as a recurring cost
  every worker pays on every turn; boot cost as a gauge on a ratchet with a
  guardrail against letting the gauge eat the law it measures; and the
  contract for an orientation kernel generated from pointers into the
  brief, projected per audience, checked in three states, and generated
  without being installed until a canary says so.
- `templates/.claude/commands/sub-qb.md` — the sixth ritual: a paste-ready
  charter for spawning a fresh sub-quarterback session that runs its own
  lane fleet and lands one digest on a tracking issue.
- A **turn-is-the-bill** block in `templates/CLAUDE.md` under Parallel By
  Default — wait inside one command, report once, read slices and name
  fields, batch independent calls, the cheapest model that can answer,
  re-key a push hold in the same step as the commit — and a boot-cost
  paragraph under "keep this file on a diet."
- `templates/.claude/commands/lane.md` — the boot-payload warning, the
  redirect-verbose-output rule, the load-only-the-tools-you-call rule, and
  a digest-first report shape.
- A `License` section in the README. The licence itself was decided during
  the 1.0 line: MIT for the code and the written method alike, with the
  share-alike candidate withdrawn (`LICENSE-DECISION.md`).
- This changelog.

Changed:

- **The kit no longer claims to ship chart tools it withholds.** 1.0's
  guides and template said in several places that a repository scanner and
  a chart query tool shipped in the box; they did not (see "Withheld" under
  1.0.0 below). Every such reference now goes through a placeholder —
  `{{CHART_SCAN_CMD}}`, `{{CHART_QUERY_CMD}}` — naming the command you
  supply, and the getting-started guide's placeholder table documents both,
  plus `{{MANAGER_REVIEW_CMD}}`.
- The licence decision record no longer cites the source project's private
  issue tracker by name; the copy that ships carries the decision and its
  reasoning on its own.

Withheld, deliberately:

- The kernel generator. Considered for 2.0 as the third candidate tool and
  withheld for the same reason as the first two: it is wired to the source
  project's own rule registry and chart. `docs/orientation-kernel.md` gives
  the contract for building one instead.
- The long-form essays behind the method, as in 1.0: published separately,
  and not a build script's to re-license.

## 1.0.0

The first public cut: a starter `CLAUDE.md`, five ritual commands (`lane`,
`morning`, `end-of-day`, `manager-pre-push-review`, `ship-and-verify`), two
guides (`getting-started`, `first-memory-surface`), an idempotent installer,
and the MIT licence.

Withheld, deliberately: every extracted tool. The repository scanner and
chart query tool carried the source project's live file inventory and
module names as literals; the pre-push review runner's checks were woven
through one platform's specific gauges. A generic reimplementation is real
work that belongs in its own release, not a substitution list. The book and
essays were withheld as already-published writing whose re-licensing is the
author's call, not a build's — and because a full read of an emitted copy
found production figures, internal names and retired positioning that no
substitution could honestly remove.
