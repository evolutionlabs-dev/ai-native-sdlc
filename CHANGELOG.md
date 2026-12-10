# Changelog

What each release of the AI-Native SDLC Kit added, changed or deliberately
withheld, and why. The why is the part worth keeping: every rule in this
kit carries its own reasoning, and so does every release decision.

## 3.0.0 (unreleased: ships together with the Attention Factory repository)

**Three more months of running a fleet in production, folded in; and, for
the first time, tools.** 2.0 wrote down what a fleet costs. 3.0 adds what
the fleet taught about forgetting inside a session, handing off, pushing
without a human on every step, and gauges that lie. It says it in fewer
words, and it ships a small toolchain that 1.0 and 2.0 could not.

Added:

- Layer labels. Every rule now carries one line under its heading:
  invariant, contract, binding, or capability (re-measure each model
  generation). `docs/layers.md` says how to read them and lists every
  invariant the kit claims, each justified from what AI is.
- `docs/receipts.md`: 30 rules, each with the generalised incident that
  taught it, the brief heading of the rule it produced, and one tag:
  observed once, observed repeatedly, or inferred.
- New rules in the brief: Compaction and Succession, Asking the Human,
  Independent Review Beats Self-Review, Rulings Are Written Down the
  Same Day, and Outside Text Is Data, Never Instructions (an invariant:
  an AI cannot reliably tell a planted instruction from a real one).
  Also: only a clear verdict may write to the record; measure before you
  diagnose; canary your own refactors; bounded queues; append,
  never rewrite; preflight covers deletions; local gates lie both ways; a
  branch never rewrites the gate that judges it.
- `templates/.claude/commands/succession.md`, the seventh routine: name a
  successor before the first compaction, audit the hand-off against its
  sources, and re-certify from source after every compaction.
- The express lane, in the brief and in `coordinator.md`, labelled
  designed, not yet measured.
- Tools, for the first time. `adopt.py` infers a repository and renders
  `AGENTS.md` from rules kept as data (`sdlc/rules/upstream.yaml` plus a
  local overlay). It proposes rather than overwrites a file a person
  changed. The `sdlc` package adds `doctor` (three states), `gate`,
  `ratchet` (floors seeded from measurement), `labels` (prints label
  commands, never runs them) and `infer`. Standard library only, Python
  3.9 or newer, no network calls. Every tool test builds its own
  throwaway repository.
- The kit checks itself. `scripts/kit_check.py` checks version agreement,
  layer labels, placeholders, links, retired vocabulary, the routine
  count, never-public terms, `consistency` (the prose brief and
  `upstream.yaml` agree on every rule's layer) and `statements` (where the
  kit names the Attention Factory statements, the brief lists all 15,
  exactly and in order), and
  counts em-dashes for information.
  Each check reports clear, breach or cannot-measure, and
  `tests/test_kit_gates.py` proves each one can fail. Scrub terms are
  stored only as SHA-256 hashes, and a seeded canary must be caught
  before the scrub may read clear.
- `scripts/build_dist.py`: a deterministic release zip and `SHA256SUMS`;
  `--check` compares a fresh build with the committed one. CI runs the
  gates on Python 3.11 and 3.12 with read-only permissions.
- A root `AGENTS.md` for agents working on this repository, so the kit
  runs on its own method; `VERSION`; and `pyproject.toml`, which installs
  the `sdlc` command.
- An optional link to the Attention Factory: a build may name which of
  its 15 public statements it serves. The kit stands alone without it.
- A "which licence covers what" table in `LICENSE-DECISION.md`.

Changed:

- **Vendor-neutral, AGENTS.md first.** `templates/AGENTS.md` is the
  starter brief; `templates/CLAUDE.md` is a three-line pointer to it. The
  routines stay in `.claude/commands/`, and the docs say how to use the
  same files as prompts with any tool. The brief is shorter than 2.0's
  694 lines, with more rules in it. The prose brief is canonical for
  every rule's wording and layer; `sdlc/rules/upstream.yaml` must agree.
- **Coordinator is the generic noun.** `sub-qb.md` becomes `coordinator.md`; the old seat names survive only in this history and the installer's rename map. <!-- kit-check: allow-retired-term -->
  The installer reports an old copy left in a target and never deletes it.
- **Push on green, with five stop classes.** The agent analyses, builds,
  tests and commits freely; the coordinator pushes when preflight, the
  meta-suite and the coverage ratchet are green on a quiet tree. Red or
  cannot-measure is not green. Customer-facing sends, money, secrets,
  deletions or history rewrites, and public surfaces wait for a human,
  per push. A plain "hold" stops every push, and an out-of-band brake
  stops scheduled work. A team that wants a human on every push says so
  in its overlay. 2.0's "ADBTC" section is now "Build Freely, Push on Green". <!-- kit-check: allow-retired-term -->
- **Plain names.** "Clean the Kitchen as You Cook" is now "Leave It
  Clean", and the gauge half of 2.0's "Physician, Heal Thyself" section
  is now "Three States: Gauges Never Hide a Failure", an invariant, with
  "The Product Path Recovers Quietly" under it as a contract.
- The routines, rewritten. Each opens with its purpose and when to run
  it. `morning` and `end-of-day` grade "what shipped" against the merge
  log, and say cannot-measure rather than "nothing shipped".
  `manager-pre-push-review` is answered before any push and asks the
  human only for a stop class (388 lines down to 237). `lane` forbids
  git writes and states what is pre-approved. `ship-and-verify` never
  pushes over a running verdict and gets first runs right.
- The guides, tightened: AGENTS.md first, push on green, the seven
  routines, and a full placeholder table in `getting-started.md`; search
  two ways and first runs in `first-memory-surface.md`; a fresh seat
  before compaction in `running-a-fleet.md`; a derived size gate in
  `orientation-kernel.md`.
- `install.py` finds templates by glob, so a new template needs no code
  change. It stays idempotent and never overwrites without `--force`. It
  now copies the guides into the target at `docs/ai-native-sdlc/`
  (never overwriting), lists every unfilled placeholder it copied, and
  takes `--commands-dir <dir>` to put the routines where a tool other
  than the default looks. `--check` writes nothing and fails while any
  placeholder is unfilled, for CI. It refuses a repository already
  adopted with `adopt.py`, since both write `AGENTS.md`.
- The release zip ships the kit's own gates (`scripts/` and `tests/`),
  so the kit can check itself from an unzipped release.
- `adopt.py` strips credentials from git remote URLs before it records
  or prints them.
- Every gate reads cannot-measure when an input it needs is missing,
  never clear.
- **Fix: the licence placeholder.** `LICENSE-MIT.txt` shipped in 2.0.0
  with its copyright holder left as an unfilled placeholder. The new
  placeholder gate caught it. The holder is now Evolution Labs.
- The README is shorter and written for people and AIs alike.
  `LICENSE-DECISION.md` paraphrases the licence ruling instead of quoting
  it.
- The 2.0.0 release files are gone from `dist/`; `build_dist.py` builds
  the release from the tree.

Withheld, deliberately:

- The source project's own structural scanner and its kernel generator,
  as in 2.0: both are wired to the source project. The
  clean-room toolchain does not replace them; the chart commands stay
  placeholders you fill.
- The optional profiles the tool design sketched (a multi-agent board, a
  decision registry, CI templates). They are not built yet, and a profile
  ships when it is built and tested, not before.
- A measured express lane. It is designed, not measured; measure your own
  canary first.
- The long-form essays, as in 1.0 and 2.0: published separately, and not
  a build's to re-license.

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
