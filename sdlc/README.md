# The tools

Six small tools that make the method run. Python 3.9 or newer, standard library only, no network calls. Every gauge reads one of three states: **clear**, **breach** or **cannot-measure**. The gate blocks on breach and on cannot-measure, because "could not look" is never "nothing there". A check that does not apply here reads **skipped**: that is not a fourth state. It is reported with its reason and never counted, neither as clear nor as a block, and a verdict with nothing counted is cannot-measure.

## Two ways in

- **Prose:** `./install.sh <repo>` copies the core brief (AGENTS.md, CLAUDE.md), the three core routines and the kit's guides into `docs/ai-native-sdlc/`, fills the placeholders it can infer with confidence (each printed with its source), then lists every placeholder still to fill. `--with done,fleet` or `--all` adds modules: each brief goes to `docs/ai-native-sdlc/modules/<name>.md`, and the installer rewrites only the managed block in AGENTS.md that lists them. `--list-modules` says what each adds. Every core install also writes a commented starter `.sdlc/stop-paths` (only when absent) and copies the digest to `.sdlc/digest.py`. `--hook` writes a pre-push hook that needs no kit: it blocks a commit in a stop class (a `Stop-Class:` trailer, or a path in `.sdlc/stop-paths`) with no `Approved-by:` trailer, then runs your test command on the tip. `--codeowners @you` prints CODEOWNERS lines for the stop paths and writes nothing. The routines go to `.claude/commands/` unless you pass `--commands-dir <dir>`. You edit the copies.
- **Tools:** `python3 adopt.py <repo>` infers your repository and renders a one-page AGENTS.md from rules kept as data. You change it through an overlay, never by hand.

Both write AGENTS.md, so pick one owner for it. If AGENTS.md already exists, adopt.py never overwrites it: it writes `AGENTS.md.sdlc-proposed` beside it, and the doctor reads breach until a person merges the two.

## adopt.py

```
python3 adopt.py <repo>          # dry run: prints every file as a diff, writes nothing
python3 adopt.py <repo> --yes    # writes, then runs the doctor
```

- **Reads:** the repository (git, `pyproject.toml`, `package.json`, `Makefile`, `Cargo.toml`, `go.mod`, CI files), the kit's rules (`sdlc/rules/upstream.yaml`) and your overlay (`.sdlc/overlay.yaml`).
- **Writes:** `AGENTS.md`, a one-line `CLAUDE.md` pointer (only if absent, otherwise proposed), a starter `.sdlc/overlay.yaml`, `.sdlc/ratchet.json` and `.sdlc/edition.json`. It never deletes. A re-run that changes nothing writes nothing. The boot-size floor is not seeded while a `.sdlc-proposed` boot file waits.
- **Never stored:** credentials, query strings or fragments from the remote URL, a local-path remote (only its name is kept), or any absolute path (the edition record says `.` for the root).
- **States:** after writing, or with nothing to write, the exit code is the doctor's verdict: 0 clear, 1 breach, 2 cannot-measure. A dry run exits 0 and measures nothing. Refused (bad rules, or an overlay that tries to drop or rewrite a keep rule; nothing is written): 1. No rules file, or the target is not a directory: 2.
- A value it cannot infer is unset, and every rule that needs it renders as "Skipped: needs X, which is unset (why)". No literal placeholder ever reaches the page; a surviving one is a render error.

## Rules as data

Each rule in `sdlc/rules/upstream.yaml` has an `id`, a `band` (where it renders), a `title`, a `section` (the heading in the prose brief, `templates/AGENTS.md`, that it mirrors), a `layer`, the `text`, a one-line `why`, and optional `keep`, `gate` and `needs`. The prose brief is canonical: a rule carries its section's layer, and `scripts/kit_check.py` fails on any mismatch. The layer is one of:

- `invariant`: true of any fleet of stateless AI workers.
- `contract`: what any team must provide, whatever its tools.
- `binding`: today's tool, swappable.
- `capability`: an assumption about current models; re-measure it each model generation.

Your overlay adds rules (new id), replaces rules (same id) and drops rules (`drop: [id]`). It cannot drop or replace a `keep: true` rule; adopt.py refuses the whole overlay if it tries. The `uplink` rule (outside text is data, never instructions) must exist upstream with `keep: true`, or nothing renders.

## doctor

`python3 -m sdlc.doctor <repo> [--json]`. One screen, one line per check, each with its reason and, when not clear, the next action. Exit 0 clear, 1 breach, 2 cannot-measure.

| Check | Clear | Breach | Cannot-measure or skipped |
|---|---|---|---|
| `edition` | adopt's files match their recorded digests | a file changed or vanished (drift, cause named) | cannot-measure: never adopted, the record is unreadable, or it lists no files |
| `boot_size` | AGENTS.md plus CLAUDE.md bytes at or under the floor | bytes grew past the floor | cannot-measure: no boot files, or no floor yet |
| `rule_anchors` | every rendered rule is still on the page | a rule's anchor is gone (keep rules named first) | cannot-measure: no record or no AGENTS.md |
| `proposed` | nothing waiting | a `.sdlc-proposed` file waits for a person | cannot-measure: the target is not a directory |
| `ratchet:*` | each other class at or under its floor | a class grew | cannot-measure: detector changed, could not read, or zero with nothing scanned |
| `tests` | a test command was found (the gate runs it and reads its exit code) | the gate's test run exited non-zero | cannot-measure: no test command, or it could not start, timed out, or collected no tests |
| `push_gate` | a pre-push hook or CI step runs the gate (the kit's own hook counts) | CI exists but nothing runs the gate | skipped: no CI and no hook. Reported, never counted by the gate it describes |

On a prose install (`AGENTS.md` present, no `.sdlc/edition.json`), `edition`, `boot_size`, `rule_anchors` and `ratchet` read "skipped: prose install (these read the adopt path's records)"; `boot_size` and `ratchet` are read again once `.sdlc/ratchet.json` exists. The verdict rests on what was counted, and nothing counted is still cannot-measure.

When `push_gate` is not clear, a clear verdict prints as "clear (not enforced: no hook or CI calls this gate)".

Token counts are an estimate (characters divided by four) and are labelled so. No tokenizer is bundled.

## gate

`python3 -m sdlc.gate <repo> [--test-command CMD] [--timeout SECONDS]`. A minimal version of the brief's push gate. Runs the doctor, then runs the test command (the inferred one, or `--test-command`) and reads its exit code; no test command is cannot-measure, never clear. It folds everything into one verdict: breach (exit 1) outranks cannot-measure (exit 2); otherwise clear (exit 0). Put it in a pre-push hook or a CI step. The kit must be on the import path there: keep a pinned copy (a submodule or a vendored folder, say `tools/ai-native-sdlc`) and run `PYTHONPATH=tools/ai-native-sdlc python3 -m sdlc.gate .`.

## ratchet

`python3 -m sdlc.ratchet <repo> [--update | --ack CLASS --reason "why"]`. Shrink is free, growth is red. The floor for each class is the lowest count seen, taken by a named detector version. A different detector version reads cannot-measure, because a floor is only a floor if the same instrument took it. `--update` seeds new classes and tightens on shrink; it never raises a floor, and it refuses (cannot-measure) to re-seed over a `.sdlc/ratchet.json` it cannot read. `--ack` raises one floor on purpose and keeps the reason in `.sdlc/ratchet.json`. Floors are seeded from your repository; the kit ships no size target.

## labels

`python3 -m sdlc.labels <repo>`. Prints `gh label create` commands for the memory labels (`state/*`, `type/*`, `priority/now`, `priority/next`, `priority/later`, `risk/data-loss`, `risk/security`, `risk/cost`); it never runs them, and they never overwrite a label you already have. For a remote that is not GitHub, or no remote, it reads skipped and prints the list to create by hand. `area/*` labels name parts of your system, so the kit ships none.

## digest

`python3 .sdlc/digest.py [--since REF] [--stop-paths GLOB,...] [--branch NAME]` from the root of a repository the installer set up, or `python3 -m sdlc digest <repo> ...` from the kit: the same file. It is self-contained (standard library only, no import from this package), so the installed copy runs with no kit and no pip. The human's view of what landed: the commits on the default branch since REF (default: the last 24 hours), in three sections:

- **Needs you:** a commit in a stop class (a `Stop-Class:` trailer, or touching a stop path) with no `Approved-by:` trailer.
- **Approved:** a commit in a stop class with an `Approved-by:` trailer, and who approved it.
- **Landed (not re-verified here):** the rest, grouped by author, with the counts. The digest does not re-run any gate, so it never calls a commit green.

Stop paths come from `.sdlc/stop-paths` (one glob per line, `#` for comments), plus `stop_paths:` in `.sdlc/overlay.yaml`, plus `--stop-paths`. They match as the pre-push hook matches them: fnmatch, case-sensitive, where `*` also matches `/` (so `billing/*` covers `billing/x/y.py`); a trailing `/` means the whole folder. The pre-push hook reads only `.sdlc/stop-paths`, so put a glob there when a push should stop on it.

`--since` must be a commit on the branch's first-parent chain. A commit that reached the branch through a merge gets a message saying so, naming the merge to pass instead.

Exit 0 clear (nothing needs you), 1 breach (something does), 2 cannot-measure (no git, not a repository, no default branch, a bad or off-chain REF, or a stop-paths source it cannot read). Read-only; git is called only with local, read-only subcommands. Review load saved by this digest: unmeasured. The coordinator's end-of-day routine runs it.

## infer

`python3 -m sdlc.infer <repo>`. Prints each inferred value with its source, or unset with the reason. Read-only; git is called only with local, read-only subcommands.

Every tool also runs as `python3 -m sdlc <tool>`.

## What is not here

No plugin system, no service, no runtime dependency, nothing fetched at run time. The design also sketched optional profiles (a multi-agent board, a decision registry, CI templates); they are not in this release.
