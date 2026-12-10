# Getting Started

This kit sets up a software lifecycle for a team whose workers are AI
agents that do not remember. It gives you three things:

- a standing brief, `AGENTS.md`, that every agent reads first;
- seven routines, written as prompt files, for the work that repeats;
- a set of working rules for running several agents against one
  repository without them stepping on each other.

It also describes, without shipping, a computed map of your repository
(the "chart") so an agent can find the right files without reading
everything.

Read this page in order the first time. Every rule in the kit carries a
layer label; `layers.md` says how to read them. `receipts.md` lists the
incident behind each rule that is new in 3.0.

---

## 1. Install

**Two ways to install.** The default is `./install.sh <target>`: it
copies the full prose brief (`templates/AGENTS.md` and the `CLAUDE.md`
pointer) and the seven routines, and you edit the copies. Expect about
20 minutes to your first routine. The alternative is
`python3 adopt.py <target>`, for teams keeping rules as data across many
repositories. It renders a compact `AGENTS.md` from
`sdlc/rules/upstream.yaml` plus a local overlay, and
`python3 -m sdlc doctor <target>` checks it in three states. Pick one
per repository. If both run, adopt proposes rather than overwrites. The
steps below follow the default; the tools are in `sdlc/README.md`.

1. **Run the installer**, or copy by hand. `./install.sh <your-repo>`
   copies the brief and the routines into your repository. It is
   idempotent, and it never overwrites a file that differs from the
   template unless you pass `--force`.
2. **Make `AGENTS.md` your brief.** It is the main file. Many agent tools
   read `AGENTS.md` at the root on their own. `CLAUDE.md` is a three-line
   pointer to it, for tools that look for that name instead. Keep the law
   in one file; a second copy drifts.
3. **Fill in every placeholder.** The full table is at the end of this
   page. An agent that reads a literal `{{TEST_RUNNER}}` does not know
   what command to run, and it will guess.
4. **Put the routines where your tool finds them.** The routines live in
   `.claude/commands/`. That path is where one tool looks for slash
   commands. With any other tool, the same files work as prompts: paste
   the file, or copy it to that tool's own prompt or command folder. The
   text is tool-neutral.
5. **Wire your own gates.** The kit ships no test runner, linter or
   staleness checker. "Bring Your Own Gates" in the brief says what each
   gate must do. Use what fits your stack.
6. **Set up a merge gate.** Something must stand between a pushed branch
   and the shared main branch: a required status check, a review bot, a
   person. The kit needs one; it does not care which.
7. **Adopt or build the chart tools** when you are ready. You need two
   commands: one that walks the repository and emits its structure
   (`{{CHART_SCAN_CMD}}`), and one that answers questions against it
   (`{{CHART_QUERY_CMD}}`). Until then, the brief is the single entry
   point, and `first-memory-surface.md` shows how to name a first
   neighborhood by hand.
8. **Starting from zero?** If you have no issues, no labels and no
   history, read `first-memory-surface.md` before your first real session.

**Merging into an existing brief.** If your repository already has an
`AGENTS.md` or `CLAUDE.md`, do not concatenate. That produces the
bloated manual the kit warns against. Keep the sections you lack, skip
what you already have, and move the result into `AGENTS.md`.

---

## 2. Your first session

Give the first session a small, well-scoped task. The point is to prove
the loop works, not to ship something ambitious.

A first session does this, in order:

1. **Sync.** Pull the latest shared branch before reading anything.
2. **Read the brief.** Confirm your tool actually loaded `AGENTS.md`. Do
   not assume it did.
3. **State the task in one line** and check whether an attachment point
   covers it. On a new repository none will; that is expected.
4. **Analyze, design, build, test, commit.** Small, on its own branch.
5. **Push on green, or stop at a stop class.** See the next section.
6. **Close the loop.** Anything worth remembering (a bug, a decision, a
   gap in the chart) becomes an issue or a doc change before the session
   ends. Nothing survives in the agent past the end of its context.

Watch one thing on this first run: did the agent follow the brief, or
did it work as if the brief did not exist? If the latter, check that
your tool injects it before you debug anything else.

---

## 3. Who pushes

**Layer:** contract

The agent analyzes, designs, builds, tests and commits freely. The
coordinator (the session that holds the merge step) pushes when three
gates are green on a quiet tree: preflight, the meta-suite, and the
coverage ratchet. Red is not green. "Could not measure" is not green.

Five stop classes wait for a human, per push:

- customer-facing sends;
- money;
- secrets: creating, rotating or exposing one;
- deletions or history rewrites;
- public surfaces.

A plain "hold" from the human stops every push until they lift it. An
out-of-band brake stops scheduled work and restores exactly what it
stopped; the brake is a contract, and how you build it is a binding.

Why: committing is local and reversible, and green gates are the
evidence a push needs. The stop classes are the actions a gate cannot
judge and a revert cannot undo. A team that wants a human on every push
may say so in its overlay. That is a stricter setting, not the default.

---

## 4. Your first routine

Run one routine end to end before adding more. Two cheap ones to start:

- **End of day** (`end-of-day.md`). Nothing uncommitted in the tree;
  every bug found has an issue; every attachment point touched has its
  "last verified" date bumped; the report says plainly whether work is
  committed, merged, shipped or done.
- **Staleness.** Run `{{STALENESS_CHECK}}` on a schedule, weekly to
  start, and read what it flags. An attachment point nobody has verified
  in months is misleading, not just old.

When a routine is scheduled, its first run is part of shipping it. Start
the first run by hand right after it merges and read the result. A job
that has never run is not shipped.

Bring in the other routines when you hit the problem each one solves:

- `lane.md` the first time you split work across agents;
- `coordinator.md` the first time one session runs a fleet of lanes;
- `succession.md` the first time a session runs long enough to compact;
- `manager-pre-push-review.md` and `ship-and-verify.md` once pushes are
  routine;
- `morning.md` once there is enough running to patrol.

Do not adopt everything on day one. A kit adopted all at once is the
"boot cost nobody reads" failure the brief warns about.

---

## Placeholder reference

Every `{{PLACEHOLDER}}` in `templates/` and in these guides. Fill each one
in the same pass. Check with `grep -rho '{{[A-Z_]*}}' .` after install:
the output should be empty.

| Placeholder | Meaning | Example |
|---|---|---|
| `{{PROJECT_NAME}}` | Your project's name, used in the brief's title. | `Acme Data Platform` |
| `{{PROJECT_ROOT}}` | The absolute path of the checkout an agent works in. | `/work/data-platform` |
| `{{REPO_URL}}` | The repository's canonical URL, for links such as the protocol issue. | `https://github.com/acme/data-platform` |
| `{{DEFAULT_BRANCH}}` | The shared main branch. | `main` |
| `{{BRANCH_PREFIX}}` | The prefix for agent work branches. | `agent` |
| `{{TEST_RUNNER}}` | The one command that runs your tests, the same for every agent and CI. | `pytest -q` or `npm test` |
| `{{META_TEST_PATH}}` | The fast, dependency-light structural suite (the meta-suite). | `tests/meta/` |
| `{{PREFLIGHT_CMD}}` | The pre-push check that selects tests from the diff, deletions included. | `python -m tools.preflight` |
| `{{COVERAGE_RATCHET_CMD}}` | The check that coverage did not fall below the committed baseline. | `python -m tools.coverage_ratchet` |
| `{{DOMAIN_CRITICAL_MARKER}}` | The tag on the few tests whose failure means a wrong result reaches a user. | `@pytest.mark.domain_critical` |
| `{{STALENESS_CHECK}}` | Flags docs and attachment points that claim to be current but are not. | `python scripts/check_stale.py` |
| `{{ROT_SCAN_CMD}}` | The end-of-day sweep: structure, dead links, stale headers, stale index entries, expired time boxes. | `python -m tools.rot_scan` |
| `{{METRICS_MODULE}}` | Reads real production data and reports the measures that decide DONE. | `python -m metrics` |
| `{{DATA_DIR}}` | Where derived production data is committed so sandboxed agents can read it. | `data/snapshots/` |
| `{{SEARCH_TOOL}}` | Lexical search over your issues and docs, the backstop for semantic search. | `python -m tools.search` |
| `{{CAPABILITY_AUDIT_CMD}}` | Checks a file against the capability registry for local copies of shared tools. | `python -m tools.capability_audit` |
| `{{ARCHITECTURE_GAUGE_CMD}}` | Reports whether your central shared data layer is carrying anything, and how healthy it is. | `python -m tools.substrate_gauge` |
| `{{ARCHITECTURE_READ_CMD}}` | Asks that data layer what it already knows about a subject. | `python -m tools.substrate_read` |
| `{{APP_PROBE_CMD}}` | Exercises the real UI or API at realistic sizes. | `npm run probe` |
| `{{ACCEPTANCE_WALK_CMD}}` | Runs a standing acceptance walk over your user-facing surfaces, if you have one. | `python -m tools.walk` |
| `{{UAT_LATEST_PATH}}` | Where that walk writes its latest result. | `status/uat_latest.json` |
| `{{WORKFLOW_LIVENESS_PATH}}` | A committed snapshot of whether each scheduled job ran. | `status/workflow_liveness.json` |
| `{{DEPLOY_HEALTH_PATH}}` | A committed snapshot of whether the live site serves what main built. | `status/deploy_health.json` |
| `{{SHIP_VERIFY_SCRIPT}}` | The conflict check run before a push. | `scripts/ship_verify.sh` |
| `{{MANAGER_REVIEW_CMD}}` | The mechanical half of the pre-push review; the judgment questions stay hand-written. | `python -m tools.pre_push_review` |
| `{{CHART_SCAN_CMD}}` | Walks the repository and emits its structural graph. Yours to build or adopt. | `python -m tools.chart_scan` |
| `{{CHART_QUERY_CMD}}` | Answers questions against the chart: which neighborhood covers a file, which tests pin it. | `python -m tools.chart_query` |
| `{{KERNEL_GEN_CMD}}` | Generates the orientation kernel and checks it with `--check` (`orientation-kernel.md`). | `python -m tools.kernel_gen` |

If you add a placeholder while adapting the kit, add a row here. An
unfilled placeholder whose meaning nobody remembers is the small rot this
kit exists to prevent.
