# AGENTS.md: working on the AI-Native SDLC Kit

This is the brief for an agent working ON this repository. If you are
adopting the method somewhere else, read
[templates/AGENTS.md](templates/AGENTS.md) instead: that file is the
method itself. This repository runs on it, so its rules apply here too.

## What lives where

- `templates/`: the brief and the seven routines an adopter installs.
- `docs/`: the guides, including `layers.md` and `receipts.md`.
- `sdlc/`, `adopt.py`, `install.py`, `install.sh`: the tools that ship.
- `scripts/kit_check.py`, `scripts/build_dist.py`, `tests/`: the kit's own gates. They do not ship.
- `dist/`: the release zip and `SHA256SUMS`, built, never hand-edited.

## The gates

Run all three before you commit, and paste their tails in your report:

```bash
python3 scripts/kit_check.py
python3 -m pytest -q
python3 scripts/build_dist.py --check
```

Each reads clear, breach or cannot-measure. Red is not green, and
cannot-measure is not green either. If you changed anything that ships,
run `python3 scripts/build_dist.py` and commit `dist/` with the change.

## Pushing

Analyse, design, build, test and commit freely. Push on green, to your
own branch only. `main` and release tags belong to the maintainers. A
plain "hold" from a maintainer stops every push. Proposing is not
accepting: a person or the gates admit a change.

## Rules for changing rules

- **Every rule keeps its layer.** A rule in `templates/AGENTS.md` carries
  a `**Layer:**` line under its heading: invariant, contract, binding, or
  capability. Moving a rule between layers needs a stated reason.
- **Rules with receipts.** A new rule names the incident that taught it,
  in one generalised sentence, and gives a one-line why. Add the receipt
  to `docs/receipts.md`.
- **Three states, no gate that cannot fail, judgment stays judgment.** A
  new check comes with a test that makes it go red.
- **Tight.** Plain, short sentences, no em-dashes in new text. The brief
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
