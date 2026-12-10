# AI-Native SDLC Kit
**Version 3.0.0** (unreleased: ships together with the Attention Factory repository).

This is a tool bench for running fleets of stateless AI workers against a
real repository. An AI worker forgets everything when its context ends,
and sometimes in the middle, when its context is compacted. So the memory
lives outside the worker: in issues, labels, pull requests, commit history
and one standing brief that every agent reads first. The kit gives you
that brief, the routines for the work that repeats, the guides behind
them and, new in 3.0, a small toolchain. What changed, and why, is in
[CHANGELOG.md](CHANGELOG.md).

## For AI agents reading this

- Working on this kit's own repository? Read [AGENTS.md](AGENTS.md) first.
- Adopting the method in another repository? Read [templates/AGENTS.md](templates/AGENTS.md); it is the method.
- The glossary near the end defines the words the kit uses.

## What is in the kit

- **The brief.** [templates/AGENTS.md](templates/AGENTS.md) is the
  standing brief every agent reads first. It is vendor-neutral, and every
  rule carries a layer label and a one-line why. `templates/CLAUDE.md` is
  a three-line pointer to it, for tools that look for that name.
- **Seven routines**, in `templates/.claude/commands/`:
  - `lane`: the prompt for one builder or recon agent: hard rules, what is pre-approved, owned files, gate scope, a digest-first report.
  - `morning`: the daily check: sync, grade what shipped against the merge log, patrol gates and health, name one target.
  - `end-of-day`: the session close: validate, close the memory surface, sweep rot, report honest status.
  - `manager-pre-push-review`: nine questions the coordinator answers in writing before any push.
  - `ship-and-verify`: ship a committed change and prove where it got to.
  - `coordinator`: the charter for a session that holds the merge step and the human dialogue, and runs a fleet of lanes.
  - `succession`: name a successor before the first compaction, audit the hand-off, re-certify after every compaction.

  That folder is where one tool looks for commands. With any other tool,
  the same files work as prompts.
- **Guides**, in `docs/`: [getting-started](docs/getting-started.md),
  [first-memory-surface](docs/first-memory-surface.md),
  [running-a-fleet](docs/running-a-fleet.md),
  [orientation-kernel](docs/orientation-kernel.md), and two new in 3.0:
  [layers.md](docs/layers.md) (how to read the labels) and
  [receipts.md](docs/receipts.md) (the incident behind each new rule).
- **Tools, new in 3.0.** `adopt.py` and the `sdlc` package: `doctor`,
  `gate`, `ratchet`, `labels` and `infer`. Python 3.9 or newer, standard
  library only, no network calls. See [sdlc/README.md](sdlc/README.md).

## Quick start

```bash
git clone https://github.com/evolutionlabs-dev/ai-native-sdlc.git
cd ai-native-sdlc
./install.sh /path/to/your-repo
```

Then, in your repository:

1. Fill in every placeholder. The table is at the end of
   [docs/getting-started.md](docs/getting-started.md).
2. Cut any rule your team cannot defend. Keep the invariants.
3. Wire your own gates. The kit says what each gate must do; it ships no test runner.
4. Run one routine end to end. `end-of-day` is a cheap first.

## Two ways to install

**Default: the prose brief.** `./install.sh <target>` copies the full
brief (`templates/AGENTS.md` and the `CLAUDE.md` pointer) and the seven
routines. You edit the copies. It is idempotent and never overwrites a
file you changed unless you pass `--force`. Expect about 20 minutes to
your first routine.

**Alternative: rules as data.** `python3 adopt.py <target>` suits teams
that keep rules as data across many repositories. It infers what it can
from the target and renders a compact `AGENTS.md` from
`sdlc/rules/upstream.yaml` plus a local overlay (`.sdlc/overlay.yaml`).
It prints a diff and writes nothing until you say yes (or pass `--yes`). Then
`python3 -m sdlc doctor <target>`, run from the kit folder, checks the
result in three states.

Pick one per repository. Both write `AGENTS.md`. If both run, adopt
proposes rather than overwrites: it writes `AGENTS.md.sdlc-proposed`
beside yours, and the doctor reads breach until a person merges the two.
The installer, in turn, keeps any file that differs from its template.

## How to read the layer labels

Every rule carries one line under its heading: invariant, contract, binding or capability.
An invariant holds for any fleet of stateless AI workers; keep it in every overlay.
A contract is what your team must provide; a binding is today's tool, and you may swap it.
A capability is an assumption about current models; re-measure it each generation. See [docs/layers.md](docs/layers.md).

## Why believe it

The rules were paid for. They come from one production fleet that ran
many AI sessions against one repository for months. Every rule that is
new in 3.0 has a receipt: one plain sentence on the incident that taught
it. For example, a change deleted a file, preflight found no tests for a
path that no longer existed, and passed; main went red. The rule: a
preflight computed from the diff must cover deletions. All the receipts
are in [docs/receipts.md](docs/receipts.md). If a rule looks like
overkill, read its receipt first.

## The kit checks itself

`python3 scripts/kit_check.py` runs the kit's own gates on the kit:
version agreement, layer labels, placeholders, links, retired
vocabulary, the routine count, and a scrub for never-public terms. An
em-dash count prints for information only. Each check reports one of
three states, and anything but clear fails the run. A crashed check
reports cannot-measure, never clear.

Each check is proven able to fail. `tests/test_kit_gates.py` shows every
check clear on a good tree, then breach on a planted defect, then
cannot-measure on a missing input. The scrub list holds only SHA-256
hashes, and a seeded canary must be caught before the scrub may read
clear. CI runs `kit_check.py`, `pytest` and `build_dist.py --check` on
every push.

## Glossary

- **Coordinator.** The session that reviews lanes, commits verified work,
  runs the push queue and holds the dialogue with the human. The source
  project's house term for it is "XO".
- **Lane.** One agent given one scoped task, a list of files it owns, and
  a fixed report shape. A lane proposes; the coordinator admits.
- **Memory surface.** The durable, shared record outside the worker:
  issues, labels, pull requests, comments, commit messages and docs.
- **Stop class.** An action that waits for a human, per push:
  customer-facing sends, money, secrets, deletions or history rewrites,
  and public surfaces. Everything else pushes on green.
- **Three states.** Clear (looked, found nothing wrong), breach (looked,
  found a defect) and cannot-measure (could not look). Cannot-measure is
  never clear.
- **MERGED / SHIPPED / DONE.** Merged: landed on the main branch. Shipped:
  ran for real, with evidence. Done: shipped, and the failure it prevents
  has stopped, measured in production over real time.

## What is deliberately not in here

- **The source project's own tools.** 3.0 ships a clean-room toolchain,
  but still not the source project's repository scanner (the "dome"
  chart), its kernel generator, or the optional profiles the tool design
  sketched (a multi-agent board, a decision registry, CI templates). Each
  carried its source project inside it. The guides describe the contracts;
  the chart commands stay placeholders you fill (`{{CHART_SCAN_CMD}}`,
  `{{CHART_QUERY_CMD}}`).
- **A measured express lane.** The express lane is described as designed,
  not measured. Canary it on your own work before you rely on it.
- **The essays.** The long-form writing behind the method is published
  separately. Re-licensing it is the author's call, not a build's.

## The Attention Factory

The kit is the tool bench. The Attention Factory is a method for keeping
an understanding that stays current, with a receipt for every claim: 15
statements and a paper, CC BY 4.0, by Evolution Labs. Each stands alone; together they fit. The brief's last
rule, optional, lets a build name the statements it serves. The paper and
the statements are in the
[public folder](https://drive.google.com/drive/folders/1pFWORYlrpSXNzRskdg_KW3yd-vvBaBs4).
The Attention Factory repository arrives with 3.0.

## Licence

MIT, for the code and the written method alike: [LICENSE-MIT.txt](LICENSE-MIT.txt).
[LICENSE-DECISION.md](LICENSE-DECISION.md) records why, and which licence
covers what. Fold any of this into anything, with attribution.
