# Getting Started

This kit sets up a software lifecycle for a team whose workers are AI
agents that do not remember. Install the core first. Add a module only
when you hit the problem it solves.

- **The core** is every invariant, plus the least you need to push on
  green: a standing brief, `AGENTS.md`, that every agent reads first; a
  `CLAUDE.md` pointer to it; and the `lane`, `coordinator` and
  `end-of-day` routines.
- **Seven modules** add the rest: `fleet`, `succession`, `done`,
  `quality`, `architecture`, `accessibility` and `attention-factory`.
  Between them they add the other four of the kit's seven routines.

Read this page in order the first time. Every rule carries a layer
label; `layers.md` says how to read them. `receipts.md` gives the
incident behind each rule that is new in 3.0.

---

## 1. Install the core

**See it work first.** From a git clone or an unzipped release:

```bash
./install.sh --demo
```

It needs only git and Python. In a few seconds, in a new temporary
directory, it installs the kit and the hook into a tiny project and
plays five steps: an agent pushes a failing test (blocked), fixes it
(through), changes a public page (blocked: it needs you), you approve it
(through), and the digest shows what landed. It never touches your
repositories, and it removes the directory when done (`--keep` keeps
it). It exits non-zero if any step misbehaves, so CI can run it too.

**Then install into your repository:**

```bash
./install.sh /path/to/your-repo --hook --commit
```

It copies `AGENTS.md` and `CLAUDE.md` to the root, the core routines to
`.claude/commands/`, and these guides to `docs/ai-native-sdlc/`. Then it
does three things:

1. **Infers what it can.** It fills `{{PROJECT_NAME}}`,
   `{{DEFAULT_BRANCH}}` and `{{TEST_CMD}}` when it can infer them with
   confidence, from your git remote and branches and from files such as
   `pyproject.toml`, `package.json`, a `Makefile`, `Cargo.toml` or
   `go.mod`. It prints each value with its source. It fills only files
   it is newly writing, never one you changed.
2. **Fills the rest with defaults.** When nothing better is found, the
   project name is the directory's name, the branch prefix is `agent`,
   the brake is "a BRAKE file at the repository root; any maintainer",
   and the standing orders go to `docs/standing-orders.md`, with a stub
   written there. Each prints as "default". So a default install leaves
   no blank, unless no test command was found. `--set NAME=VALUE`
   changes any of them. `--no-infer` turns inference and defaults off.
   The table at the end of this page explains each placeholder.
3. **Commits the install,** with `--commit`. See "Your first push" in
   the next section.

Other options:

- `--commit` makes the install commit itself; `--approver NAME` names
  who approves it.
- `--check` writes nothing. It exits 0 when no placeholder is left in
  the installed files, modules included, and the modules block is
  current (clear); 1 otherwise (breach); and 2 when there is no
  installed `AGENTS.md` to read (cannot-measure). Put it in CI.
- `--force` overwrites a file that differs from the kit's. Without it,
  a file you changed is kept and reported. The guides are never
  overwritten.
- `--test-command '<cmd>'` sets `{{TEST_CMD}}` and the hook's command
  when inference cannot find it, or finds the wrong one.
- `--commands-dir <dir>` puts the routines where another tool looks.
  By default they go to `.claude/commands/`, where Claude Code looks for
  slash commands. With any tool, the same files work as plain prompts:
  paste the file. The text is tool-neutral.

**Two ways to install. Pick one per repository.** The steps on this page
follow the prose path, `install.sh`. The other path is rules as data:
`python3 adopt.py <target>` renders a compact rule set into `AGENTS.md`
from `sdlc/rules/upstream.yaml` plus `.sdlc/overlay.yaml`, and
`python3 -m sdlc doctor <target>` checks it in three states. Your team
edits the overlay and re-runs adopt; nobody edits `AGENTS.md` by hand.
Both paths write `AGENTS.md`, so each refuses or proposes rather than
overwrite the other's. The tools are described in `sdlc/README.md` in
the kit.

**Merging into an existing brief.** If your repository already has an
`AGENTS.md` or `CLAUDE.md`, do not concatenate. Keep the core sections
you lack, skip what you already have, and keep the law in one file. A
second copy drifts.

---

## 2. Turn on the hook

```bash
./install.sh /path/to/your-repo --hook
```

This writes `.git/hooks/pre-push`, a small shell script. The hook needs
no kit and no pip. On every push it does two things, cheapest first:

1. **Stop classes.** It reads every commit being pushed. A commit with a
   `Stop-Class:` trailer, or touching a path that matches a glob in
   `.sdlc/stop-paths`, blocks the push as "needs you" unless it carries an
   `Approved-by:` trailer. A human approves by adding that trailer
   (`git commit --amend --trailer 'Approved-by: <name>'`), which is the
   record. The amend happens before the commit is pushed, so it never
   rewrites a shared commit; once a commit is on the remote, approve with
   `SDLC_APPROVED` instead. `SDLC_APPROVED=<name> git push` approves one push but writes
   nothing into history, so the digest will still list those commits
   under "Needs you"; prefer the trailer.
   A push that rewrites the default branch's history (not a fast-forward)
   or deletes it is blocked the same way, by what it does, with no label.
   No commit can carry a trailer for that, so a person approves it with
   `SDLC_APPROVED=<name>`. Other branches are not guarded this way; the
   brief still says never rebase a branch someone else has fetched.
2. **Tests.** It runs your test command on the commit you have checked
   out and blocks the push when the tests fail (breach), and when the
   command cannot run or the tree is not quiet (cannot-measure). Quiet
   means no uncommitted change to a tracked file; untracked files do not
   count, so keep scratch files out of the test path.
   Cannot-measure is not green. It cannot tell a weakened test from a
   good one; the `quality` module's meta-suite and coverage ratchet can.
   It tests the tip only, not every commit in the push.

`.sdlc/stop-paths` is a file in your repository, one glob per line, `*`
matching across folders. The installer writes it with examples commented
out; uncomment or add your own and commit it. The hook and the digest
both read it.

`--hook` refuses, and writes nothing, when a pre-push hook it did not
write already exists (call your test command from your own hook
instead) or when no test command is known (pass `--test-command
'<cmd>'`). A hook from an older kit is upgraded.

The hook guards its own rules. A commit that changes `.sdlc/stop-paths`
or `.sdlc/digest.py` is a stop class ("gate change"). Stop paths are read
from the default branch on the remote as well as from the working copy,
so a branch cannot empty the list to slip through. An `Approved-by:`
whose name or email is the commit's own author does not count, and
neither does `SDLC_APPROVED` set to the author. So give each agent its
own git identity (the `/lane` prompt shows how), and approve under a name
that is yours, not an agent's.

**Your first push.** The install commit is a gate change, so it needs a
person. With `--commit`, the installer makes that commit itself, as
`ai-native-sdlc installer <installer@localhost>`, with an `Approved-by:`
trailer naming you: `--approver NAME`, else your `git config user.name`.
You are not its author, so the hook counts your approval and the first
push goes through. It commits only the files it wrote, never
`git add -A`; work you had staged stays staged. It refuses, and writes
nothing, when no name is known or the name is the installer's own.
Without `--commit`, commit the files yourself, then approve under a name
that is not the commit's author: amend from another identity, push with
`SDLC_APPROVED=<that name>`, or ask someone else.

Know its limits. The hook stops mistakes, not a determined agent: an
agent can write `Approved-by:` under a name not its own, edit the
remote-tracking ref the hook reads, or skip the hook with `git push
--no-verify`, and a fresh clone has none until someone runs `--hook`
again. The digest shows the names, so a person can see it. The real
enforcement is on the server; see the next section.

### If your agents open pull requests

Make the server hold the same line. `./install.sh <repo> --ci` writes
`.github/workflows/sdlc-gate.yml` and `.sdlc/pr_gate.py`; the workflow
runs two jobs on every pull request and review:

1. **`tests` runs your test command.** Require it in branch protection,
   and a red pull request cannot merge.
2. **`stop-classes` holds stop classes for a person.** It classifies the
   pull request's commits as the hook does (trailer, stop paths in any
   case, gate change; the list is read from the base as well as the
   head, and the base's copy of the gate does the judging). If any commit
   is in a stop class, it passes only when the pull request has an
   approving review, on its current head, from someone who is neither
   its author nor the author of any of those commits. An `Approved-by:`
   trailer does not count here: anyone can write one. Require this check
   too. On another host, `pr_gate.py --reviews-json <file>` takes the
   approvals from wherever you keep them.
3. **Let the rest merge on green.** Everything outside the stop paths
   merges when the check passes, with no human review, and shows up in the
   digest. That is the trade the kit proposes; whether it suits your risk
   is your call.

Its limits. Give agents their own account or app token: if they open
pull requests with yours, you are the author and cannot approve them.
The host cannot tell a person's account from an agent's, so restrict who
may approve, and put `.github/workflows/` under CODEOWNERS
(`./install.sh <repo> --codeowners @you` prints the lines for your stop
paths) so a pull request cannot quietly rewrite the workflow. The
workflow is tested here against recorded API answers, not yet on a live
host. `python3 .sdlc/digest.py --prs` lists open pull requests, flagged,
when `gh` is installed.

`python3 -m sdlc gate <repo>` is the same gate with the doctor's checks
folded in. It needs the kit on the import path; see `sdlc/README.md`.

---

## 3. Your first session

Give the first session a small, well-scoped task. The point is to prove
the loop works, not to ship something ambitious.

1. **Sync.** Pull the latest shared branch before reading anything.
2. **Read the brief.** Confirm your tool actually loaded `AGENTS.md`. Do
   not assume it did.
3. **State the task in one line.**
4. **Analyze, design, build, test, commit.** Small, on its own branch.
5. **Push on green, or stop at a stop class.** See the next section.
6. **Close the loop.** Anything worth remembering (a bug, a decision, a
   gap) becomes an issue or a doc change before the session ends.
   Nothing survives in the agent past the end of its context.

Watch one thing on this first run: did the agent follow the brief, or
work as if it did not exist? If the latter, check that your tool injects
it before you debug anything else.

---

## 4. Who pushes

**Layer:** contract

The agent analyzes, designs, builds, tests and commits freely. The
coordinator (the session that holds the merge step) pushes when your
test command passes on a quiet tree: no verdict in flight, no sibling
mid-edit. The hook enforces it. Red is not green. Cannot-measure is not
green. The `quality` module adds stronger gates: preflight, the
meta-suite and the coverage ratchet.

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
says so in its overlay. That is a stricter setting, not the default.

---

## 5. The daily digest

The digest is the human's view of what landed. It is how one person
keeps up with many lanes without reading every pull request.

```bash
python3 .sdlc/digest.py --since <ref>
```

The installer put `digest.py` in your repository; run it from the root.
It needs only Python. (`python3 -m sdlc digest <repo>` from the kit runs
the same code.) It lists what landed on the default branch since the
ref (with no `--since`, the last 24 hours), one line per commit, and is
read-only. It has four sections:

- **Needs you:** in a stop class (a `Stop-Class:` trailer, or touching a
  path in `.sdlc/stop-paths`) with no `Approved-by:`. Either something got
  past the hook, or it was approved for one push with `SDLC_APPROVED`,
  which leaves no record. Look now.
- **Approved:** in a stop class, with who approved it.
- **Waiting to land:** every remote branch not yet merged into the
  default branch, with commits ahead, last author and age. A branch that
  holds an unapproved stop-class commit is flagged "needs you" and listed
  first. This is the queue; `--no-branches` hides it. It sees only what
  you have fetched.
- **Landed (not re-verified here):** the rest, counted by author. The
  digest never re-runs a gate, so it never calls a commit green.

`--stop-paths` adds globs for one run. A `stop_paths:` list in
`.sdlc/overlay.yaml` is read too, for repositories on the adopt path, but
by the digest only: the hook reads `.sdlc/stop-paths` alone, so put every
path you want blocked there.

It exits 0 when nothing needs you, 1 when something does, and 2 when
it cannot measure (for example, the ref is unknown). Never read exit 2
as "nothing landed". The coordinator's `end-of-day` routine runs the
digest and posts it, stop-class items first.

How much review this leaves for a person has not been measured. Measure
it on your own repository before you rely on it.

---

## 6. Add a module when you need it

```bash
./install.sh --list-modules                        # each module, what it adds, when you need it
./install.sh /path/to/your-repo --with fleet,done  # add one or more
./install.sh /path/to/your-repo --all              # add all seven
```

A module's rules install to `docs/ai-native-sdlc/modules/<name>.md`, and
its routines, if any, to the commands folder. The core `AGENTS.md` holds
one managed block, between `<!-- sdlc:modules:begin -->` and
`<!-- sdlc:modules:end -->`, listing each installed module, its file and
when to read it. The installer rewrites only that block.

When each one earns its place (`--list-modules` prints the same, from
each module's own brief):

- `fleet`: one coordinator runs more than a few lanes, or lanes run in
  sandboxes that cannot reach everything. Its companion guide is
  `running-a-fleet.md`.
- `succession`: one session coordinates long enough for its context to
  compact, or hands over to another. Adds the `succession` routine.
- `done`: your changes run in production or on a schedule, and "it
  merged" keeps being reported as "it works". Adds `ship-and-verify` and
  `morning`.
- `quality`: pushes are routine and the test command alone no longer
  catches what reaches users. Adds the stronger push gates and
  `manager-pre-push-review`.
- `architecture`: agents read the wrong files or edit outside their
  task. Adds the chart and attachment points.
- `accessibility`: anything you ship is read or used by a person.
- `attention-factory`: your team also uses the Attention Factory paper.

Do not adopt everything on day one. A kit adopted all at once is the
"boot cost nobody reads" failure the core warns about. A core routine
never depends on module text; where a step needs a module, it says "if
the <name> module is installed".

---

## 7. Your first routine

Run one routine end to end before adding more. Start with `end-of-day`:
nothing uncommitted in the tree, every bug found has an issue, the
digest is read, and the report says plainly whether work is committed,
merged, shipped or done.

When a routine is scheduled, its first run is part of shipping it.
Start the first run by hand right after it merges and read the result.
A job that has never run is not shipped.

Starting from zero, with no issues, labels or history? Read
`first-memory-surface.md` before your first real session.

---

## Placeholder reference

Every `{{PLACEHOLDER}}` in `templates/` and in these guides. "Needed by"
says which install uses it: `core`, a module name, or `guide` for one
that only a guide mentions. Fill only the rows for what you installed.
The installer prints each value it filled, with its source, and lists
the unfilled ones it copied. `./install.sh <target> --check` fails while
any is left.

| Placeholder | Needed by | Meaning | Example |
|---|---|---|---|
| `{{PROJECT_NAME}}` | core | Your project's name, used in the brief's title. Filled by the installer: inferred, else the directory's name. | `Acme Data Platform` |
| `{{DEFAULT_BRANCH}}` | core | The shared main branch. Filled by the installer when it can infer it. | `main` |
| `{{TEST_CMD}}` | core | The one command that runs your tests, the same for every agent, the hook and CI. Filled by the installer when it can infer it. 2.0 called it `TEST_RUNNER`. | `python -m pytest` or `npm test` |
| `{{BRANCH_PREFIX}}` | core | The prefix for agent work branches. The installer's default is the example. | `agent` |
| `{{BRAKE_LOCATION}}` | core | Where the out-of-band brake lives, and who may pull it. The installer's default is the example. | `a BRAKE file at the repository root; any maintainer` |
| `{{STANDING_ORDERS_PATH}}` | core | Where the standing orders (the dated rulings every seat reads) live. The installer's default is the example. | `docs/standing-orders.md` |
| `{{CAPABILITY_AUDIT_CMD}}` | fleet, quality | Checks a file against the capability registry for local copies of shared tools. | `python -m tools.capability_audit` |
| `{{DONE_FLOOR}}` | done | The shortest hold, in days, before a change may be called DONE. Write its reason beside it. | `7` (a weekly job runs at least once) |
| `{{DONE_CAP}}` | done | The longest hold, in days; past it, report "extended watch". Write its reason beside it. | `30` (longer than any release cycle) |
| `{{DONE_TRACKER_CMD}}` | done | Lists each change class under a DONE hold: its window, days held, and any backslide. | `python -m tools.done_tracker` |
| `{{QUEUE_BOARD_CMD}}` | done | Shows the open-work queue by priority label, items waiting on a human, and open, claimed and cleared counts. | `python -m tools.queue_board` |
| `{{SHIP_VERIFY_SCRIPT}}` | done | The conflict check run before a push. | `scripts/ship_verify.sh` |
| `{{WORKFLOW_LIVENESS_PATH}}` | done | A committed snapshot of whether each scheduled job ran. | `status/workflow_liveness.json` |
| `{{DEPLOY_HEALTH_PATH}}` | done | A committed snapshot of whether the live site serves what main built. | `status/deploy_health.json` |
| `{{UAT_LATEST_PATH}}` | done | Where the acceptance walk writes its latest result. | `status/uat_latest.json` |
| `{{METRICS_MODULE}}` | quality | The production-data referee for DONE: reads real production data and says whether the failure a change prevents has stopped. | `python -m metrics` |
| `{{PREFLIGHT_CMD}}` | quality | The pre-push check that selects tests from the diff, deletions included. | `python -m tools.preflight` |
| `{{META_TEST_PATH}}` | quality | The fast, dependency-light structural suite (the meta-suite). | `tests/meta/` |
| `{{COVERAGE_RATCHET_CMD}}` | quality | The check that coverage did not fall below the committed baseline. | `python -m tools.coverage_ratchet` |
| `{{DOMAIN_CRITICAL_MARKER}}` | quality | The tag on the few tests whose failure means a wrong result reaches a user. | `@pytest.mark.domain_critical` |
| `{{DATA_DIR}}` | quality | Where derived production data is committed so sandboxed agents can read it. | `data/snapshots/` |
| `{{STALENESS_CHECK}}` | quality, architecture | Flags docs and attachment points that claim to be current but are not. | `python scripts/check_stale.py` |
| `{{MANAGER_REVIEW_CMD}}` | quality | The mechanical half of the pre-push review; the judgment questions stay hand-written. | `python -m tools.pre_push_review` |
| `{{COVERAGE_LOOKUP_CMD}}` | quality | Names the area and index entry that cover a file, so a reviewer can tell live from retired. | `python -m tools.coverage_lookup` |
| `{{SEARCH_TOOL}}` | quality, guide | Lexical search over your issues and docs, the backstop for semantic search. | `python -m tools.search` |
| `{{ARCHITECTURE_GAUGE_CMD}}` | quality | Reports whether your central shared data layer is carrying anything, and how healthy it is. | `python -m tools.data_layer_health` |
| `{{ARCHITECTURE_READ_CMD}}` | quality | Asks that data layer what it already knows about a subject. | `python -m tools.data_layer_query` |
| `{{APP_PROBE_CMD}}` | quality | Exercises the real UI or API at realistic sizes. | `npm run probe` |
| `{{ACCEPTANCE_WALK_CMD}}` | quality | Runs a standing acceptance walk over your user-facing surfaces, if you have one. | `python -m tools.walk` |
| `{{CHART_SCAN_CMD}}` | architecture | Walks the repository and emits its structural graph. Yours to build or adopt. | `python -m tools.chart_scan` |
| `{{CHART_QUERY_CMD}}` | architecture | Answers questions against the chart: which neighborhood covers a file, which tests pin it. | `python -m tools.chart_query` |
| `{{REPO_URL}}` | guide | The repository's canonical URL, for links such as the protocol issue (`first-memory-surface.md`). | `https://github.com/acme/data-platform` |
| `{{KERNEL_GEN_CMD}}` | guide | Generates the orientation kernel and checks it with `--check` (`orientation-kernel.md`). | `python -m tools.kernel_gen` |

Extra stop classes are not a placeholder: list them on the overlay line
in `AGENTS.md`, and add their paths to `.sdlc/stop-paths` so the hook
blocks them and the digest flags them.

If you add a placeholder while adapting the kit, add a row here. An
unfilled placeholder whose meaning nobody remembers is the small rot
this kit exists to prevent.
