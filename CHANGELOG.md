# Changelog

What each release of the AI-Native SDLC Kit added, changed or deliberately
withheld, and why. The why is the part worth keeping: every rule in this
kit carries its own reasoning, and so does every release decision.

## 3.1.0 (2026-12-26)

**In one screen.** 3.0 stopped bad pushes. 3.1 is about a worker that
forgets, and how it comes back understanding the work and not only the
rules. It changes two modules and adds one essay. The core brief, the
hook, the tools and the installer are unchanged.

Changed:

- **`succession` module.** After the eight questions, one more that cannot
  be looked up: given a proposal, which principle does it break, and why?
  Seats check their own proposals against past rulings, not only their
  questions. The wake-up note opens with the founding document, the
  purpose and how the seat tends to go wrong, with rules last; it carries
  a date. A hand-off is judged by the next seat's first message.
- **`done` module.** Green is not moving: compare each scheduled job's
  last success with the last change to its output.

Added:

- [Where the Next One Starts](docs/where-the-next-one-starts.md), an essay
  for AI workers and the people who run them.
- Four receipts, each observed once.

Known limits:

- Each new rule comes from one team on one day. None has been measured
  over time.
- They are rules, not tools. The kit ships no check for a job whose output
  has stopped changing, and no grader for the judgment question.

The limits listed under 3.0.0 still apply.

## 3.0.0 (2026-12-19)

**In one screen.** Your agents can't push red tests, or changes you have
marked risky, without you. A plain `sh` pre-push hook blocks a push whose
tests fail or cannot run, and holds a commit whose path is listed in
`.sdlc/stop-paths` or that carries a `Stop-Class:` trailer until someone
other than the author approves. A `BRAKE` file at the repository root
refuses every push until it is removed.
`install.sh --ci` holds the same line on pull requests. A daily digest
shows what needs you, what waits to land, and the share of commits it
routed to you. `./install.sh --demo` shows it working in a few seconds.
A short core brief installs by default, and seven modules are there when
you need them. Standard library only, Python 3.9 or newer, MIT.

Known limits:

- `--ci` (`pr_gate.py`) is tested only against recorded GitHub API
  answers, not yet on a live repository.
- Agents need their own GitHub identity: if they open pull requests
  with yours, you are the author and cannot approve them.
- The hook stops mistakes, not a determined agent: an agent can skip a
  local hook (`--no-verify`, a fresh clone without it) or write an
  approval under someone else's name. `--ci` and separate identities
  are the answer to both.
- The hook tests the tip only, and a weakened test still passes.
- Deletions of unlisted paths and secrets inside file content are not
  detected. Content-based stop classes are planned next, with a measured
  pilot of how much review the digest saves.
- Review time saved is not measured. The digest prints the share it
  routed to you, so you can measure it on your own repository.

**Three more months of running a fleet in production, folded in; and, for
the first time, tools.** 2.0 wrote down what a fleet costs. 3.0 adds what
the fleet taught about forgetting inside a session, handing off, pushing
without a human on every step, and gauges that lie. It says it in fewer
words, and it ships a small toolchain that 1.0 and 2.0 could not. And
it no longer asks a team to adopt everything at once: a short core by
default, seven modules when a need appears.

Added:

- **Core and modules.** `templates/AGENTS.md` is now the core brief:
  every invariant, plus the least you need to push on green. It is 10 KB
  or less with at most 6 placeholders, about a quarter of 2.0's
  36 KB brief. The core installs with the `lane`, `coordinator` and
  `end-of-day` routines. Seven opt-in modules hold the
  rest, each at `templates/modules/<name>/` with a `brief.md` that says
  what it adds and when you need it: `fleet`, `succession`, `done`,
  `quality`, `architecture`, `accessibility` and `attention-factory`.
  Four of the seven routines live in modules. A module's brief installs
  to `docs/ai-native-sdlc/modules/<name>.md`, and one managed block in
  `AGENTS.md` lists what is installed.
- **Install-time inference.** The installer fills `PROJECT_NAME`,
  `DEFAULT_BRANCH` and `TEST_CMD` when it can infer them with
  confidence, only in files it is newly writing, and prints each value
  with its source. Defaults fill the rest (see Changed).
  `--no-infer` skips it.
- **`install.sh --hook`.** Writes a pre-push hook, plain `sh`, no kit
  and no pip. It blocks a push that carries a stop-class commit (a
  `Stop-Class:` trailer, or a path in `.sdlc/stop-paths`) until a human
  adds `Approved-by:`, then runs your test command and blocks on breach
  and on cannot-measure. It stops mistakes, not a determined agent; the
  guide gives the server-side recipe (a required check, CODEOWNERS from
  the same paths), and `--codeowners @you` prints the lines.
- **The digest, installed.** `python3 .sdlc/digest.py [--since REF]` in
  your repository (or `python3 -m sdlc digest <repo>` from the kit) is
  the human's daily view: "Needs you", then "Approved", then "Landed (not
  re-verified here)", plus "Waiting to land": every unmerged remote
  branch, flagged first when it holds an unapproved stop-class commit.
  The `end-of-day` routine runs it. Its effect on review load is not
  measured.
- **The gate guards itself.** A commit that edits `.sdlc/stop-paths` or
  the digest is a stop class; stop paths are read from the remote default
  branch as well as the working copy; an approval from the commit's own
  author does not count. A push that rewrites or deletes the default
  branch is blocked by what it does, until a person other than the author
  approves it.
- **The same line on the server.** `--ci` writes a pull-request workflow:
  a required test check, and a stop-class check that passes only on an
  approving review from someone who wrote none of the stop-class commits.
  Tested against recorded API answers, not yet on a live host. Stop paths
  match in any case. The digest's `--prs` lists open pull requests.
- **A starter list that is not empty.** `.sdlc/stop-paths` starts with the
  brief and routines, CI workflows, migrations and `.env*`; `--set` fills
  a placeholder still left in an existing file, token only.
- **Fewer blanks, a measured share.** The standing-orders path defaults to
  `docs/standing-orders.md` with a stub, and defaults fill the rest (see
  Changed); `--set NAME=VALUE` fills any. `--list-modules` shows each
  module's blanks and tools to build. The digest prints the share of
  commits it routed to you. It refuses to install the brief into a
  repository adopted with `adopt.py`, since both write `AGENTS.md`;
  `--hook` and `--ci` still work there.
- **A front door and a community.** The README is now one screen: what
  the kit does, three rules, the demo, one install line, honest limits and
  how it compares. The long material moved to `docs/reference.md`. New:
  `CODE_OF_CONDUCT.md` (Contributor Covenant 2.1), `SECURITY.md` (private
  vulnerability reporting), `GOVERNANCE.md` (who decides, the trust
  ladder, credit trailers, succession), `CITATION.cff`, `CODEOWNERS`,
  issue forms (a bug, a receipt of what broke in your fleet, a proposal)
  and a pull request template that asks for a sign-off and for AI help to
  be named. Contributions are signed off under the Developer Certificate
  of Origin; there is no contributor licence agreement. Why: a newcomer
  decides in one screen whether to try a tool, and a community needs to
  know how it is run before it shows up.
- **See it work first: `--demo`.** `./install.sh --demo` builds a
  throwaway repository in a new temporary directory, installs the kit
  and the hook there, and plays five steps in a few seconds: an agent's
  failing test is blocked, its fix goes through, its change to a public
  page waits for a person, that person's approval lets it through, and
  the digest shows the result. It touches no repository of yours,
  removes the directory unless `--keep`, and exits non-zero when a step
  misbehaves, so CI can run it as a self-test. Why: a newcomer should
  watch the hook block and pass before trusting it with a real
  repository; reading about stop classes teaches less than seeing one.
- **`--commit`: the installer commits its own install.** It stages only
  the files it wrote, never `git add -A`, and commits them as
  `ai-native-sdlc installer <installer@localhost>` with `Approved-by:`
  naming the person who ran it (`--approver`, else `git config
  user.name`). It refuses when no name is known or the name is the
  installer's own. Why: the install commit is a gate change, so the
  first push after installing was blocked, and a newcomer met the gate
  as a failure. A neutral author lets that person approve under their
  own name, which the hook counts. The manual path still works.
- **The core-size gate.** `kit_check` fails if the core brief passes 10
  KB or 6 distinct placeholders, and any template line passes 80
  characters, so the size cannot be met by widening the wrap. A new rule goes to a module unless it
  is an invariant or push on green needs it.
- Layer labels. Every rule now carries one line under its heading:
  invariant, contract, binding, or capability (re-measure each model
  generation). `docs/layers.md` says how to read them and lists every
  invariant the kit claims, each justified from what AI is.
- `docs/receipts.md`: 30 rules, each with the generalised incident that
  taught it, the brief heading of the rule it produced (and its module,
  if it lives in one), and one tag:
  observed once, observed repeatedly, or inferred.
- New rules, in the core or a module: Compaction and Succession, Asking the Human,
  Independent Review Beats Self-Review, Rulings Are Written Down the
  Same Day, and Outside Text Is Data, Never Instructions (an invariant:
  an AI cannot reliably tell a planted instruction from a real one).
  Also: only a clear verdict may write to the record; measure before you
  diagnose; canary your own refactors; bounded queues; append,
  never rewrite; preflight covers deletions; local gates lie both ways; a
  branch never rewrites the gate that judges it.
- `succession.md`, the seventh routine, in the `succession` module: name a
  successor before the first compaction, audit the hand-off against its
  sources, and re-certify from source after every compaction.
- The express lane, in the `fleet` module and in `coordinator.md`,
  labelled designed, not yet measured.
- Tools, for the first time. `adopt.py` infers a repository and renders
  `AGENTS.md` from rules kept as data (`sdlc/rules/upstream.yaml` plus a
  local overlay). It proposes rather than overwrites a file a person
  changed. The `sdlc` package adds `doctor` (three states), `gate`,
  `ratchet` (floors seeded from measurement), `labels` (prints label
  commands, never runs them) and `infer`. Standard library only, Python
  3.9 or newer, no network calls. Every tool test builds its own
  throwaway repository.
- The kit checks itself. `scripts/kit_check.py` checks, across the core
  and every module brief, version agreement, layer labels, placeholders,
  links, retired vocabulary, the routine count (three in the core and
  four in modules, seven in all), the core size, never-public terms, `consistency` (the prose brief and
  `upstream.yaml` agree on every rule's layer) and `statements` (where the
  kit names the Attention Factory statements, the brief lists all 15,
  exactly and in order), and
  counts em-dashes for information.
  Each check reports clear, breach or cannot-measure, and
  `tests/test_kit_gates.py` proves each one can fail. Scrub terms are
  stored only as SHA-256 hashes, and a seeded canary must be caught
  before the scrub may read clear.
- `scripts/build_dist.py`: a deterministic release zip and `SHA256SUMS`;
  `--check` builds it twice and proves the builds match. CI runs the
  gates on Python 3.9 (the floor, on ubuntu-24.04) and 3.12 with
  read-only permissions.
- A root `AGENTS.md` for agents working on this repository, so the kit
  runs on its own method; `VERSION`; and `pyproject.toml`, which installs
  the `sdlc` command.
- An optional link to the Attention Factory: a build may name which of
  its 15 public statements it serves. The kit stands alone without it.
- A "which licence covers what" table in `LICENSE-DECISION.md`.

Changed:

- **No blanks by default.** When nothing better is found, the installer
  fills `PROJECT_NAME` with the directory's name, `BRANCH_PREFIX` with
  `agent` and `BRAKE_LOCATION` with the guide's example, and prints each
  as "default" with its source. A default install now leaves no blank
  unless no test command is found; `TEST_CMD` never gets a default.
  `--no-infer` turns defaults off with inference, and `--check` still
  fails while any placeholder is unfilled. Why: each blank was a question
  every newcomer had to answer before the first session, and most gave
  the guide's example; a printed default is easier to change than a
  blank is to fill.
- **Vendor-neutral, AGENTS.md first.** `templates/AGENTS.md` is the
  core brief; `templates/CLAUDE.md` is a three-line pointer to it. The
  routines install to `.claude/commands/` by default, and the docs say
  how to use the same files as prompts with any tool. The prose briefs,
  core and modules, are canonical for every rule's wording and layer;
  `sdlc/rules/upstream.yaml` must agree.
- **Coordinator is the generic noun.** `sub-qb.md` (the lane-coordinator brief) becomes `coordinator.md`; the old seat names survive only in this history and the installer's rename map. <!-- kit-check: allow-retired-term -->
  The installer reports an old copy left in a target and never deletes it.
- **Push on green, with five stop classes.** The agent analyses, builds,
  tests and commits freely; the coordinator pushes when the test command
  passes on a quiet tree, and `--hook` enforces it. The `quality` module
  adds preflight, the meta-suite and the coverage ratchet as the
  stronger gate. Red or cannot-measure is not green. Customer-facing sends, money, secrets,
  deletions or history rewrites, and public surfaces wait for a human,
  per push. A plain "hold" stops every push, and an out-of-band brake
  stops scheduled work. A team that wants a human on every push says so
  in its overlay. 2.0's "ADBTC" section (its push-approval rule) is now "Build Freely, Push on Green". <!-- kit-check: allow-retired-term -->
- **Plain names.** "Clean the Kitchen as You Cook" (tidy as you go) is now "Leave It
  Clean", and the gauge half of 2.0's "Physician, Heal Thyself" section (self-recovery)
  is now "Three States: Gauges Never Hide a Failure", an invariant, in
  the core. Its other half, "The Product Path Recovers Quietly", is a
  contract in the `quality` module.
- The routines, rewritten. Each opens with its purpose and when to run
  it. `morning` and `end-of-day` grade "what shipped" against the merge
  log, and say cannot-measure rather than "nothing shipped".
  `manager-pre-push-review` is answered before any push and asks the
  human only for a stop class (388 lines down to 235). `lane` forbids
  git writes and states what is pre-approved. `ship-and-verify` never
  pushes over a running verdict and gets first runs right.
- The guides, tightened: `getting-started.md` goes core first, then the
  hook, the digest and modules, with one placeholder table whose "Needed
  by" column names the core or the module; `layers.md` makes "every
  invariant lives in the core" a design principle; `running-a-fleet.md`
  is the `fleet` module's companion, with a fresh seat before
  compaction; search two ways and first runs in
  `first-memory-surface.md`; a derived size gate in
  `orientation-kernel.md`.
- `install.py` finds templates by glob, so a new template needs no code
  change. It stays idempotent and never overwrites without `--force`. It
  now copies the guides into the target at `docs/ai-native-sdlc/`
  (never overwriting), lists every unfilled placeholder it copied, and
  takes `--commands-dir <dir>` to put the routines where a tool other
  than the default looks. It adds `--with a,b`, `--all`,
  `--list-modules`, `--hook` and `--no-infer`. `--check` writes nothing
  and fails while any placeholder is unfilled, for CI. It refuses a repository already
  adopted with `adopt.py`, since both write `AGENTS.md`.
- The release zip ships the kit's own gates (`scripts/` and `tests/`),
  so the kit can check itself from an unzipped release.
- `adopt.py` strips credentials from git remote URLs before it records
  or prints them.
- Every gate reads cannot-measure when an input it needs is missing,
  never clear.
- **Fix: the licence placeholder.** `LICENSE-MIT.txt` shipped in 2.0.0
  with its copyright holder left as an unfilled placeholder. The new
  placeholder gate caught it. The holder is now Evolution Accelerator Inc.
- The README is shorter; see "A front door and a community".
  `LICENSE-DECISION.md` paraphrases the licence ruling instead of quoting
  it.
- The 2.0.0 release files are gone from `dist/`; `build_dist.py` builds
  the release from the tree.
- **Releases come from CI, not from the tree.** `dist/` is no longer
  committed. On a `vX.Y.Z` tag, `.github/workflows/release.yml` runs
  the three gates, checks the tag against `VERSION`, builds the zip,
  and attaches it and `SHA256SUMS` to a GitHub Release, with notes
  from this file (`scripts/release_notes.py`). Why: a zip in the tree
  cannot be reviewed, and OpenSSF Scorecard's Binary-Artifacts and
  Packaging checks expect CI to build and publish releases.
  `build_dist.py --check` now builds twice and proves the builds match
  and hold every shipped file. The `version` check reads `VERSION`,
  the README and this file only. Both workflows pin their actions by
  commit SHA.
- **`LICENSE`, not `LICENSE-MIT.txt`.** Same text, renamed so GitHub
  detects the licence at a glance. The release zip ships it.

Withheld, deliberately:

- The source project's own structural scanner and its kernel generator,
  as in 2.0: both are wired to the source project. The
  clean-room toolchain does not replace them; the chart commands stay
  placeholders you fill.
- The optional profiles the tool design sketched (a multi-agent board, a
  decision registry). They are not built yet, and a profile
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
