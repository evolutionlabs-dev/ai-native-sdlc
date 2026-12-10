# AI-Native SDLC Kit
**Version 3.0.0** (unreleased: ships together with its companion, the
[Attention Factory](#the-attention-factory) repository).

A small method for running AI coding agents against a real repository,
when the agents forget everything between sessions. It installs a short
core brief, the routines for daily work and, if you ask, a pre-push
hook; seven opt-in modules add the rest when you need it.

AI agents: working on this kit, read [AGENTS.md](AGENTS.md). Adopting
it elsewhere, read [templates/AGENTS.md](templates/AGENTS.md), the core.

## If your agents flood you with pull requests

The answer is a mechanism, not a habit. Three parts are code you can test
on your own repository in the first hour:

1. **The pre-push hook blocks red.** `./install.sh <repo> --hook` writes a
   plain `sh` hook that runs your tests and blocks the push when they fail,
   and also when they could not run at all.
2. **The same hook blocks stop classes until you say yes.** Customer-facing
   sends, money, secrets, deletions or history rewrites, public surfaces: a
   commit marked with a `Stop-Class:` trailer, or touching a path you list
   in `.sdlc/stop-paths`, does not leave the machine until it carries
   `Approved-by:` from a human. A force push that rewrites the default
   branch, or deletes it, is blocked by what it does, with no label needed.
   The starter list already holds the brief and routines (`AGENTS.md`,
   `.claude/commands/`), CI workflows, migrations and `.env*`; add your
   own money and public paths, which only you know.
3. **The digest is your daily view, queue included.** `python3
   .sdlc/digest.py` lists what needs you first, then what you approved,
   then every branch still waiting to land (flagged ones first), then a
   count of what landed.

The hook guards its own rules: a commit that edits `.sdlc/stop-paths` is
itself a stop class, the list is read from the default branch as well as
the working copy, and an `Approved-by:` from the commit's own author does
not count. Give each agent its own git identity so that shows.

And one part is a practice the kit gives you prompts for: lanes (one
agent, one task, one branch) propose; one coordinator session holds your
dialogue and admits work on green.

```
$ python3 .sdlc/digest.py --since v1.4.0                       (abridged)
Needs you (1)
  8be04d2  pricing page copy  (lane-docs)
      touches docs/public/pricing.md (stop path docs/public/*)
Approved (1)
  3f2a91c  billing: change the refund window  (Approved-by: Dana)
Waiting to land (3 branch(es); 1 needs you)
  needs you  origin/lane/billing  2 ahead, last by lane-billing, 3 h ago
             origin/lane/parser   4 ahead, last by lane-parser, 1 h ago
             origin/lane/tests    1 ahead, last by lane-tests, 20 min ago
Landed (not re-verified here) (37 commit(s), 4 author(s))
  lane-parser (14)   lane-tests (11)   lane-docs (8)   you (4)
Routed to you: 1 of 39 commit(s) landed (3%); 1 of 3 branch(es) waiting.
Review load saved: unmeasured. The routed share above is measured; ...
```

Honest limits. The hook stops mistakes, not a determined agent: an agent
can write a trailer under a name not its own, or skip the hook. It tests
the tip, and a weakened test passes. If your agents open pull requests,
`./install.sh <repo> --ci` adds a workflow that holds the same line on
the server: a required test check, and a stop-class check that passes
only on an approving review from someone who wrote none of those commits
([getting started](docs/getting-started.md) has the recipe and its
limits; it is tested against recorded API answers, not yet on a live
host). The digest reads branches; `--prs` adds open pull requests. And
how much human review all this saves has not been measured: the digest
prints the share of commits it routed to you, so measure it on your own
repository against what you read today.

## Quick start

Four commands, from a clone of this repository (add `--ci` to the hook
line if your agents open pull requests):

```bash
git clone https://github.com/evolutionlabs-dev/ai-native-sdlc.git && cd ai-native-sdlc
./install.sh ~/src/your-repo              # the core, the digest, stop-paths
./install.sh ~/src/your-repo --hook       # no red tip, no unapproved stop class
./install.sh --list-modules               # what you can add, and when
```

Fill the two blanks on the first run with `--set BRAKE_LOCATION=...
--set BRANCH_PREFIX=...`, or later the same way. Your first push after
installing needs you: it adds `.sdlc/stop-paths`
and `.sdlc/digest.py`, which are gate files. Approve it as a person:
`git commit --amend --trailer 'Approved-by: <your name>'`, under a name
that is not the commit's author (working alone, commit the install as
`git -c user.name=installer commit ...`). Add a module later, when its
"you need it when" is true:
`./install.sh ~/src/your-repo --with fleet`.

From the release zip, the first line is
`unzip ai-native-sdlc-3.0.0.zip && cd ai-native-sdlc-3.0.0`. The kit
needs Python 3.9 or newer and nothing else.

What the core install prints (abridged):

```
inferred (filled only in files written now; existing files are never edited):
  PROJECT_NAME    your-repo          from pyproject.toml
  DEFAULT_BRANCH  main               from local branches
  TEST_CMD        python3 -m pytest  from pyproject.toml [tool.pytest]
  wrote      AGENTS.md, CLAUDE.md, .sdlc/digest.py, .sdlc/stop-paths
  wrote      docs/standing-orders.md  (the standing-orders stub)
  wrote      .claude/commands/coordinator.md   (and end-of-day.md, lane.md)
  wrote      docs/ai-native-sdlc/getting-started.md   (and the other guides)
2 placeholders to fill (each is explained in docs/ai-native-sdlc/getting-started.md):
  {{BRAKE_LOCATION}}  {{BRANCH_PREFIX}}
```

The installer fills the four placeholders it can infer (or that you give
with `--set NAME=VALUE`), writes a standing-orders stub, and lists the
rest. `--check` writes nothing and fails while any is unfilled; put it in
CI. It never overwrites a file you changed without `--force`.

## Core and modules

The core is every invariant, plus the least you need to push on green:
`AGENTS.md` (10 KB or less, about 2,500 tokens that every agent
re-reads on every turn; a gate checks it) and a `CLAUDE.md`
pointer to it. Of the kit's seven routines, the core installs `lane`,
`coordinator` and `end-of-day`; modules add the rest. Each module adds
one concern.

| Module | Adds | You need it when |
|---|---|---|
| `fleet` | cost per turn, the express lane, lane rules learned, canary rollouts, one canonical tool, hand-offs from sandboxed agents | one coordinator runs more than a few lanes, or lanes run in sandboxes that cannot reach everything |
| `succession` | the hand-off between coordinator sessions, an exam graded against the record, re-certification after compaction; routine `succession` | one session coordinates long enough to compact, or hands over to another |
| `done` | MERGED, SHIPPED and DONE as three claims, first runs done right, a hold before DONE; routines `ship-and-verify`, `morning` | your changes run in production or on a schedule, and "it merged" keeps being reported as "it works" |
| `quality` | independent review, study to the test, quiet recovery on the product path, the stronger push gate (preflight, meta-suite, coverage ratchet); routine `manager-pre-push-review` | pushes are routine and the test command alone no longer catches what reaches users |
| `architecture` | the chart: a computed map of the repository, and attachment points for each kind of task | agents read the wrong files or edit outside their task |
| `accessibility` | every surface works for every reader, with checks automated | anything you ship is read or used by a person |
| `attention-factory` | naming which of the 15 Attention Factory statements a build serves | your team also uses the Attention Factory paper |

Start with the core. Add a module when its "you need it when" is true,
not before. `--with a,b` adds modules; `--all` adds all seven. A module's
rules install to `docs/ai-native-sdlc/modules/<name>.md`, its routines to
the commands folder, and one managed block in `AGENTS.md` lists what is
installed and when to read it. The installer rewrites only that block.

The routines install to `.claude/commands/` by default.
`--commands-dir <dir>` puts them where another tool looks, and any tool
can use them as plain prompts. `AGENTS.md` itself is vendor-neutral.

## Two ways to install

Pick one per repository. Both write `AGENTS.md`, so each refuses or
proposes rather than overwrite the other's.

**Prose, with modules (default).** `./install.sh` as above. Your team
edits `AGENTS.md` and the module files freely after that.

**Rules as data.** `python3 adopt.py <repo>` renders a compact rule set
into `AGENTS.md` from `sdlc/rules/upstream.yaml` plus your
`.sdlc/overlay.yaml`, and `python3 -m sdlc doctor <repo>` checks it in
three states. Your team edits the overlay and re-runs adopt, never
`AGENTS.md`. Adopt prints a diff and writes nothing until you say yes.
It gives you the rules page only: add the hook and digest with
`./install.sh <repo> --hook`; the routines and guides come with the prose
path. See [sdlc/README.md](sdlc/README.md).

## Why believe it

Partly, you should not. The receipts in
[docs/receipts.md](docs/receipts.md) are one fleet's incidents: one
team, one repository, several months. They are generalised, and you
cannot verify them. Each is tagged observed once, observed repeatedly,
or inferred, so you can weigh it.

What you can verify:

- **The tools' behaviour.** More than 300 tests. Every gate in the kit
  is proven able to fail: each is shown clear on a good tree, breach on
  a planted defect and cannot-measure on a missing input.
- **The hook and the digest, on your own repository, within the hour.**
  Install the core and the hook, commit a failing test, and watch the
  push stop. Run the digest over last week and judge whether it tells
  you what you needed.

If you run the kit somewhere new, send your own receipts: what broke,
what the rule should have said. See [CONTRIBUTING.md](CONTRIBUTING.md).

## The kit checks itself

The release zip ships the kit's own gates. The first two run from the
unzipped folder; the third needs a clone, because the release is built
from git:

```bash
python3 scripts/kit_check.py          # the kit's gates, on the kit
python3 -m pytest -q                  # proves each gate can fail (needs pytest)
python3 scripts/build_dist.py --check # clone only: dist/ matches a fresh build
```

`kit_check` covers version agreement, layer labels in the core and
every module, documented placeholders, links, retired vocabulary, the
routine count, a scrub for never-public terms, prose and rules-as-data
agreement, the Attention Factory statement list, and the core-size gate
(10 KB or less, 6 placeholders or fewer). Anything but clear fails
the run, and a crashed check reads cannot-measure, never clear. The
scrub list holds only hashes, and a seeded canary must be caught before
it may read clear. CI runs all three on every push.

## Glossary

- **Core, module.** What every install gets, and an opt-in set of
  rules, and sometimes routines, for one concern.
- **Seat.** A role a session holds, such as coordinator or lane.
- **Coordinator.** The session that holds the human dialogue, reviews
  lanes, commits verified work and runs the push queue. It runs on the
  strongest model tier.
- **Lane.** One agent, one scoped task, a list of files it owns and a
  fixed report shape. A lane proposes; the coordinator admits.
- **Standing orders.** The dated, written rulings every seat reads, each
  with a one-line why.
- **Memory surface.** The durable record outside the worker: issues,
  labels, pull requests, commit messages and docs.
- **Stop class.** An action that waits for a human, per push:
  customer-facing sends, money, secrets, deletions or history rewrites,
  public surfaces. Everything else pushes on green.
- **Three states.** Clear (looked, found nothing wrong), breach (looked,
  found a defect), cannot-measure (could not look). Cannot-measure is
  never clear.
- **Layer.** Every rule says whether it is an invariant (true of any
  fleet of AI workers), a contract (what your team must provide), a
  binding (today's tool) or a capability (re-measure each model
  generation). See [docs/layers.md](docs/layers.md).
- **Chart, attachment point.** A computed map of the repository, and a
  named neighborhood on it. Both live in the `architecture` module.

## What is deliberately not in here

- **A measured review load.** How much human review a fleet run this
  way leaves has not been measured.
- **A measured express lane.** It is designed, not measured. Canary it.
- **More inference.** The installer fills four values. The other two
  (the brake and the branch prefix) are decisions only your team can
  make.
- **A test runner, linter or chart scanner.** The kit says what each
  gate must do. The hook runs your test command; the `quality` module
  describes the stronger gates you bring.
- **The source project's own tools and the long-form essays.** Each
  carried its source project inside it, or is not a build's to
  re-license.

## The Attention Factory

The kit is the tool bench. The Attention Factory is a method for keeping
an understanding current, with a receipt for every claim: 15 statements
and a paper, CC BY 4.0, by Evolution Labs. Each stands alone; together
they fit. The optional `attention-factory` module lets a build name the
statements it serves. The paper and statements are in the
[public folder](https://drive.google.com/drive/folders/1pFWORYlrpSXNzRskdg_KW3yd-vvBaBs4).
The Attention Factory repository arrives with 3.0.

## Licence

MIT, for the code and the written method alike: [LICENSE-MIT.txt](LICENSE-MIT.txt).
[LICENSE-DECISION.md](LICENSE-DECISION.md) records why, and which licence
covers what. What changed in this release is in [CHANGELOG.md](CHANGELOG.md).
