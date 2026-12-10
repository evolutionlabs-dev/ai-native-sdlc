# SPDX-License-Identifier: MIT
"""Grade an adoption. One screen; every check reads clear, breach or
cannot-measure. A check that does not apply here reads skipped: it is
reported with its reason and never counted as clear.

A prose install (install.sh: AGENTS.md present, no .sdlc/edition.json)
has none of the adopt path's records, so edition, boot_size, rule_anchors
and ratchet read "skipped: prose install (these read the adopt path's
records)". boot_size and ratchet are read again once .sdlc/ratchet.json
exists (python3 -m sdlc.ratchet <target> --update seeds it). The verdict
then rests on what was counted; nothing counted is cannot-measure.

Checks:
  edition       the files adopt.py wrote still match their recorded digests
                (a mismatch is drift, and the cause is named; a record that
                lists no files is cannot-measure)
  boot_size     boot-file bytes against the ratchet floor
  rule_anchors  every rendered rule is still on the page, keep rules first
  proposed      no .sdlc-proposed file is waiting for a person to merge
  ratchet:*     every other ratchet class (shrink free, growth red)
  tests         a test command was found (none is cannot-measure: the gate
                has nothing to run). ``sdlc gate`` runs it; the doctor does not.
  push_gate     whether a pre-push hook or CI step runs the gate
                (reported, never counted by the gate it describes). When
                nothing runs it, a clear verdict reads
                "clear (not enforced: no hook or CI calls this gate)".

Usage:  python3 -m sdlc.doctor <target> [--json]
Exit:   the gate's code: 0 clear, 1 breach, 2 cannot-measure.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from . import boot_cost, edition, ratchet
from .gate import BREACH, CANNOT, CLEAR, SKIPPED, Reading, verdict, verdict_line
from .infer import infer
from .render import anchors_in

PLACEHOLDER_DETECTOR = "placeholders@1"
GATE_MARKERS = ("sdlc.gate", "sdlc/gate.py", "# ai-native-sdlc-kit: pre-push hook")
PROSE = "prose install (these read the adopt path's records)"
CI_GLOBS = (".github/workflows/*.yml", ".github/workflows/*.yaml", ".gitlab-ci.yml",
            "bitbucket-pipelines.yml", ".circleci/config.yml", "azure-pipelines.yml", "Jenkinsfile")


def ratchet_counts(root: Path, overrides: dict | None = None) -> dict[str, ratchet.Count]:
    """Read every ratchet class. overrides: planned boot-file text (adopt's plan)."""
    root = Path(root)
    counts = {"boot_bytes": boot_cost.count(root, overrides)}
    n, scanned, errors = 0, 0, []
    for name in boot_cost.BOOT_FILES:
        data, err = boot_cost.boot_bytes(root, name, overrides)
        if err:
            errors.append(err)
            continue
        if data is None:
            continue
        n += data.decode("utf-8", errors="replace").count("{{")
        scanned += 1
    counts["placeholders"] = (ratchet.Count(None, PLACEHOLDER_DETECTOR, reason="; ".join(errors)) if errors
                              else ratchet.Count(n, PLACEHOLDER_DETECTOR, population=scanned))
    return counts


def _edition_check(root: Path, rec: dict | None, problem: str) -> Reading:
    if rec is None:
        return Reading("edition", CANNOT, problem, "run adopt.py against this repository")
    drift = []
    for rel, digest in sorted(rec.get("files", {}).items()):
        p = root / rel
        if not p.exists():
            drift.append(f"{rel} was deleted after adopt wrote it")
        elif edition.sha256(p.read_bytes()) != digest:
            drift.append(f"{rel} changed since adopt wrote it (a hand edit?)")
    ed = rec.get("kit", {}).get("edition", "unknown")
    if not rec.get("files"):
        return Reading("edition", CANNOT, f"edition {ed}; the record lists no files, so nothing can be compared",
                       "re-run adopt.py so it records what it wrote", {"edition": ed})
    if drift:
        return Reading("edition", BREACH, "; ".join(drift),
                       "move the change into .sdlc/overlay.yaml and re-run adopt.py", {"edition": ed})
    return Reading("edition", CLEAR, f"edition {ed}; {len(rec.get('files', {}))} files match their record",
                   "", {"edition": ed})


def _anchor_check(root: Path, rec: dict | None, problem: str) -> Reading:
    if rec is None:
        return Reading("rule_anchors", CANNOT, problem)
    page = root / "AGENTS.md"
    if not page.exists():
        return Reading("rule_anchors", CANNOT, "AGENTS.md is missing, so no anchor can be read",
                       "re-run adopt.py")
    found = anchors_in(page.read_text(encoding="utf-8", errors="replace"))
    anchors = rec.get("rules", {}).get("anchors", {})
    if not anchors:
        return Reading("rule_anchors", CANNOT, "the edition record lists no rule anchors")
    keep = set(rec.get("rules", {}).get("keep", []))
    missing = sorted(rid for rid, a in anchors.items() if a not in found)
    if missing:
        lost_keep = [m for m in missing if m in keep]
        why = f"{len(missing)} of {len(anchors)} rules missing from AGENTS.md: {', '.join(missing)}"
        if lost_keep:
            why += f" (including keep rules {', '.join(lost_keep)})"
        nxt = ("review AGENTS.md.sdlc-proposed and merge it by hand" if (root / "AGENTS.md.sdlc-proposed").exists()
               else "re-run adopt.py; put house changes in .sdlc/overlay.yaml")
        return Reading("rule_anchors", BREACH, why, nxt)
    return Reading("rule_anchors", CLEAR, f"all {len(anchors)} rules anchored ({len(keep)} keep)")


def _proposed_check(root: Path) -> Reading:
    if not root.is_dir():
        return Reading("proposed", CANNOT, f"{root} is not a directory, so no proposed file can be looked for")
    waiting = sorted(str(p.relative_to(root)) for p in root.glob("*.sdlc-proposed"))
    if waiting:
        return Reading("proposed", BREACH, f"waiting for a person: {', '.join(waiting)}",
                       "merge each by hand, then delete the .sdlc-proposed file")
    return Reading("proposed", CLEAR, "no proposed files waiting")


def _tests_check(values: dict) -> Reading:
    v = values["test_command"]
    if v.is_set:
        return Reading("tests", CLEAR, f"`{v.value}` found ({v.source}); the gate runs it")
    return Reading("tests", CANNOT, f"no test command, so the push gate cannot measure: {v.reason}",
                   "add a test runner, or pass --test-command to python3 -m sdlc.gate")


def _hooks_dir(root: Path) -> Path | None:
    try:
        cp = subprocess.run(["git", "-C", str(root), "rev-parse", "--git-path", "hooks"],
                            capture_output=True, text=True, timeout=30, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    if cp.returncode != 0:
        return None
    p = Path(cp.stdout.strip())
    return p if p.is_absolute() else root / p


def _gate_check(root: Path, values: dict) -> Reading:
    where = []
    hooks = _hooks_dir(root)
    if hooks is not None and (hooks / "pre-push").exists():
        if any(m in (hooks / "pre-push").read_text(errors="replace") for m in GATE_MARKERS):
            where.append("the pre-push hook")
    for pattern in CI_GLOBS:
        for p in sorted(root.glob(pattern)):
            if any(m in p.read_text(errors="replace") for m in GATE_MARKERS):
                where.append(str(p.relative_to(root)))
    if where:
        return Reading("push_gate", CLEAR, "the gate runs from " + ", ".join(where), gates=False)
    ci = values["ci_provider"]
    if not ci.is_set:
        return Reading("push_gate", SKIPPED, f"no pre-push hook runs the gate and {ci.reason}",
                       "run `./install.sh <repo> --hook` from the kit (push-on-green and stop classes), "
                       "or add `python3 -m sdlc.gate .` to a pre-push hook", gates=False)
    return Reading("push_gate", BREACH, f"CI is {ci.value} but no step or pre-push hook runs the gate",
                   "add a CI step that runs `python3 -m sdlc.gate .` (non-zero blocks)", gates=False)


def prose_install(root: Path) -> bool:
    """True for an install.sh install: AGENTS.md present, no .sdlc/edition.json."""
    return (root / "AGENTS.md").is_file() and not (root / edition.EDITION_REL).exists()


def run(target: str | Path) -> list[Reading]:
    root = Path(target).resolve()
    values = infer(root)
    rec, problem = edition.load(root)
    base, bproblem = ratchet.load(root / ratchet.BASELINE_REL)
    prose = prose_install(root)
    no_floor = prose and not (root / ratchet.BASELINE_REL).exists()
    readings = [
        Reading("edition", SKIPPED, PROSE) if prose else _edition_check(root, rec, problem),
        Reading("boot_size", SKIPPED, PROSE) if no_floor else boot_cost.reading(root, base, bproblem),
        Reading("rule_anchors", SKIPPED, PROSE) if prose else _anchor_check(root, rec, problem),
        _proposed_check(root),
    ]
    counts = {k: v for k, v in ratchet_counts(root).items() if k != "boot_bytes"}
    if no_floor:
        readings.append(Reading("ratchet", SKIPPED, PROSE))
    elif base is None:
        readings.append(Reading("ratchet", CANNOT, bproblem))
    else:
        rest = {"classes": {k: v for k, v in base.get("classes", {}).items() if k != "boot_bytes"}}
        readings.extend(ratchet.evaluate(rest, counts))
    readings.append(_tests_check(values))
    readings.append(_gate_check(root, values))
    return readings


def format_screen(readings: list[Reading]) -> str:
    lines = []
    for r in readings:
        tag = "" if r.gates else "  (reported, not gated)"
        lines.append(f"{r.state:<15} {r.check:<22} {r.reason}{tag}")
        if r.next_action and r.state != CLEAR:
            lines.append(f"{'':<15} {'':<22} next: {r.next_action}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    as_json = "--json" in argv
    args = [a for a in argv if a != "--json"]
    readings = run(args[0] if args else ".")
    state, code, _ = verdict(readings)
    if as_json:
        print(json.dumps({"verdict": state, "verdict_line": verdict_line(readings),
                          "readings": [r.as_dict() for r in readings]}, indent=2))
    else:
        print(format_screen(readings))
        print(f"verdict: {verdict_line(readings)}")
    return code


if __name__ == "__main__":
    sys.exit(main())
