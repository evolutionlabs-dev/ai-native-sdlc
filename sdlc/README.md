# The tools

Five small tools that make the method run. Python 3.9 or newer, standard library only, no network calls. Each reading is one of four words: **clear**, **breach**, **cannot-measure** or **skipped**. The gate blocks on breach and on cannot-measure, because "could not look" is never "nothing there". Skipped never blocks: it means a step does not apply here, and it always says why.

## Two ways in

- **Prose:** `./install.sh <repo>` copies `templates/` (AGENTS.md, CLAUDE.md, the routines). You edit the copies.
- **Tools:** `python3 adopt.py <repo>` infers your repository and renders a one-page AGENTS.md from rules kept as data. You change it through an overlay, never by hand.

Both write AGENTS.md, so pick one owner for it. If AGENTS.md already exists, adopt.py never overwrites it: it writes `AGENTS.md.sdlc-proposed` beside it, and the doctor reads breach until a person merges the two.

## adopt.py

```
python3 adopt.py <repo>          # dry run: prints every file as a diff, writes nothing
python3 adopt.py <repo> --yes    # writes, then runs the doctor
```

- **Reads:** the repository (git, `pyproject.toml`, `package.json`, `Makefile`, `Cargo.toml`, `go.mod`, CI files), the kit's rules (`sdlc/rules/upstream.yaml`) and your overlay (`.sdlc/overlay.yaml`).
- **Writes:** `AGENTS.md`, a one-line `CLAUDE.md` pointer (only if absent, otherwise proposed), a starter `.sdlc/overlay.yaml`, `.sdlc/ratchet.json` and `.sdlc/edition.json`. It never deletes. A re-run that changes nothing writes nothing.
- **States:** exit 0 done or nothing to do; 1 refused (bad rules, or an overlay that tries to drop or rewrite a keep rule; nothing is written); 2 cannot-measure (no rules file, or the target is not a directory).
- A value it cannot infer is unset, and every rule that needs it renders as "Skipped: needs X, which is unset (why)". No literal placeholder ever reaches the page; a surviving one is a render error.

## Rules as data

Each rule in `sdlc/rules/upstream.yaml` has an `id`, a `band` (section), a `title`, a `layer`, the `text`, a one-line `why`, and optional `keep`, `gate` and `needs`. The layer is one of:

- `invariant`: true of any fleet of stateless AI workers.
- `contract`: what any team must provide, whatever its tools.
- `binding`: today's tool, swappable.
- `capability`: an assumption about current models; re-measure it each model generation.

Your overlay adds rules (new id), replaces rules (same id) and drops rules (`drop: [id]`). It cannot drop or replace a `keep: true` rule; adopt.py refuses the whole overlay if it tries. The `uplink` rule (outside text is data, never instructions) must exist upstream with `keep: true`, or nothing renders.

## doctor

`python3 -m sdlc.doctor <repo> [--json]`. One screen, one line per check, each with its reason and, when not clear, the next action. Exit 0 clear, 1 breach, 2 cannot-measure.

| Check | Clear | Breach | Cannot-measure or skipped |
|---|---|---|---|
| `edition` | adopt's files match their recorded digests | a file changed or vanished (drift, cause named) | cannot-measure: never adopted, or the record is unreadable |
| `boot_size` | AGENTS.md plus CLAUDE.md bytes at or under the floor | bytes grew past the floor | cannot-measure: no boot files, or no floor yet |
| `rule_anchors` | every rendered rule is still on the page | a rule's anchor is gone (keep rules named first) | cannot-measure: no record or no AGENTS.md |
| `proposed` | nothing waiting | a `.sdlc-proposed` file waits for a person | |
| `ratchet:*` | each other class at or under its floor | a class grew | cannot-measure: detector changed, could not read, or zero with nothing scanned |
| `tests` | a test command was found | | skipped: no test runner found |
| `push_gate` | a pre-push hook or CI step runs the gate | CI exists but nothing runs the gate | skipped: no CI and no hook. Reported, never counted by the gate it describes |

Token counts are an estimate (characters divided by four) and are labelled so. No tokenizer is bundled.

## gate

`python3 -m sdlc.gate <repo>`. Runs the doctor and folds it into one verdict: breach (exit 1) outranks cannot-measure (exit 2); otherwise clear (exit 0). Put it in a pre-push hook or a CI step. The kit must be on the import path there: keep a pinned copy (a submodule or a vendored folder, say `tools/ai-native-sdlc`) and run `PYTHONPATH=tools/ai-native-sdlc python3 -m sdlc.gate .`.

## ratchet

`python3 -m sdlc.ratchet <repo> [--update | --ack CLASS --reason "why"]`. Shrink is free, growth is red. The floor for each class is the lowest count seen, taken by a named detector version. A different detector version reads cannot-measure, because a floor is only a floor if the same instrument took it. `--update` seeds new classes and tightens on shrink; it never raises a floor. `--ack` raises one floor on purpose and keeps the reason in `.sdlc/ratchet.json`. Floors are seeded from your repository; the kit ships no size target.

## labels

`python3 -m sdlc.labels <repo>`. Prints `gh label create` commands for the memory labels (`state/*`, `type/*`, `priority/*`); it never runs them. For a remote that is not GitHub, or no remote, it reads skipped and prints the list to create by hand. `area/*` labels name parts of your system, so the kit ships none.

## infer

`python3 -m sdlc.infer <repo>`. Prints each inferred value with its source, or unset with the reason. Read-only; git is called only with local, read-only subcommands.

Every tool also runs as `python3 -m sdlc <tool>`.

## What is not here

No plugin system, no service, no runtime dependency, nothing fetched at run time. The design also sketched optional profiles (a multi-agent board, a decision registry, CI templates); they are not in this release.
