# AGENTS.md: working on the AI-Native SDLC Kit

This is the brief for an agent working ON this repository. If you are
adopting the method somewhere else, read
[templates/AGENTS.md](templates/AGENTS.md) instead: that file is the
core of the method. This repository runs on it, so its rules apply here
too.

## What lives where

- `templates/AGENTS.md` (the core brief), `templates/CLAUDE.md` and
  `templates/.claude/commands/` (the `lane`, `coordinator` and
  `end-of-day` routines): the core every adopter installs.
- `templates/modules/<name>/`: the seven opt-in modules. Each has a
  `brief.md` that opens with "**Adds:**" and "**You need it when:**",
  and some have `commands/` holding the rest of the seven routines.
- `docs/`: the guides, including `layers.md` and `receipts.md`.
- `sdlc/`, `adopt.py`, `install.py`, `install.sh`: the tools that ship.
- `scripts/kit_check.py`, `scripts/build_dist.py`, `tests/`: the kit's own gates. They ship in the release zip, so the kit can check itself from it; the installer does not copy them into a target.
- `dist/`: the release zip and `SHA256SUMS`. It is built, never
  committed: `scripts/build_dist.py` writes it locally, and the release
  workflow builds it on a version tag and attaches it to a GitHub Release.

## The gates

Run all three before you commit, and paste their tails in your report:

```bash
python3 scripts/kit_check.py
python3 -m pytest -q
python3 scripts/build_dist.py --check
```

`kit_check` reads the core brief and every module `brief.md`. It
includes `consistency` (the prose briefs and `sdlc/rules/upstream.yaml`
agree on every rule's layer), `statements` (where the kit names the
Attention Factory statements, all 15 appear, exactly and in order), the
routine count (the core's three plus four in modules, seven in all) and
the core-size gate. Each check reads clear, breach or cannot-measure.
Red is not green, and cannot-measure is not green either.
`build_dist --check` builds the zip twice and proves both builds match
and hold every shipped file. Never commit `dist/`: a maintainer pushes
a `vX.Y.Z` tag, and CI builds and publishes the release.

## Pushing

Analyse, design, build, test and commit freely. Push on green, to your
own branch only. `main` and release tags belong to the maintainers. A
plain "hold" from a maintainer stops every push. Proposing is not
accepting: a person or the gates admit a change.

## Rules for changing rules

- **Core or module.** A new rule goes to a module unless it is an
  invariant or push on green needs it. The core is every invariant plus
  the least you need to push on green, and the core-size gate keeps it
  there: `templates/AGENTS.md` stays at 10 KB or less and 6
  placeholders or fewer. When the gate goes red, move a rule out; never
  trim an invariant's clause to fit.
- **Core routines stand alone.** A core routine never depends on module
  text. A step that needs a module says "if the <name> module is
  installed".
- **The prose brief is canonical.** The core brief and the module
  briefs set each rule's wording and layer; `sdlc/rules/upstream.yaml`
  must agree, and names the brief heading it mirrors in `section:`.
  Edit the brief first.
- **Every rule keeps its layer.** Every rule heading, in the core and in
  every module, carries a `**Layer:**` line, and so does every `###`
  subsection: invariant, contract, binding, or capability. Moving a rule
  between layers needs a stated reason.
- **Rules with receipts.** A new rule names the incident that taught it,
  in one generalised sentence, and gives a one-line why. Add the receipt
  to `docs/receipts.md`, naming the brief heading (and its module, if
  any), tagged observed once, observed repeatedly, or inferred.
- **Three states, no gate that cannot fail, judgment stays judgment.** A
  new check comes with a test that makes it go red.
- **Tight.** Plain, short sentences, no em-dashes in new text. The core
  should get shorter, not longer.
- **Vendor-neutral.** "Your agent", "the coordinator". The old seat
  names fail the vocabulary check.

## Never public

Nothing from any private project enters this repository: no names of
people, customers or repositories; no identifying numbers, prices or
bills; no infrastructure or vendor details; no quotes from anyone.
Generalise each incident into a plain sentence that keeps its shape. The
scrub gate checks hashed terms, but it cannot know every name. You are
the first check.

## Where to read next

[CONTRIBUTING.md](CONTRIBUTING.md) for the full bars,
[docs/layers.md](docs/layers.md) for the labels, and
[CHANGELOG.md](CHANGELOG.md) for what changed and why.
