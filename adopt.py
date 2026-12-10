#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Adopt ai-native-sdlc in a repository: python3 adopt.py <target> [--yes]

1. Infers the default branch, remote, project name and root, test runner and
   CI provider from the target itself. Anything not found is unset, and each
   step that needs it reads "skipped" with the reason. A remote URL is stored
   without credentials, query or fragment; a local-path remote is stored by
   its name only.
2. Renders AGENTS.md from the kit's rules (sdlc/rules/upstream.yaml) plus the
   target's overlay (.sdlc/overlay.yaml). Keep rules, the uplink rule first,
   cannot be removed by an overlay.
3. Prints every file it would write as a unified diff, then writes only with
   --yes (or a yes at an interactive prompt). It never overwrites a file it
   did not write: an existing AGENTS.md or CLAUDE.md gets a .sdlc-proposed
   sibling instead. It never deletes and makes no network call.
4. Writes .sdlc/edition.json (what was rendered, from what; never an
   absolute path) and seeds .sdlc/ratchet.json (the boot-size floor), then
   runs the doctor. The floor is never seeded while an .sdlc-proposed boot
   file waits for a person, because the page it would measure is not final.
5. Closes by naming the next step, `./install.sh <target> --hook`: the
   pre-push hook that enforces push-on-green and the stop classes. On an
   adopted repository it writes only the hook, .sdlc/stop-paths and
   .sdlc/digest.py, never AGENTS.md.

Exit: after writing, or when nothing needs writing, the doctor's verdict
(0 clear, 1 breach, 2 cannot-measure). A dry run exits 0 and measures
nothing. Refused (bad rules or overlay): 1. No rules or no target: 2.
Standard library only; Python 3.9 or newer.
"""
from __future__ import annotations

import argparse
import difflib
import shlex
import sys
from dataclasses import dataclass
from pathlib import Path

KIT = Path(__file__).resolve().parent
sys.path.insert(0, str(KIT))

from sdlc import doctor, edition, ratchet  # noqa: E402
from sdlc.gate import verdict, verdict_line  # noqa: E402
from sdlc.infer import infer  # noqa: E402
from sdlc.labels import commands as label_commands  # noqa: E402
from sdlc.render import (GENERATED_MARKER, RULES_DIR, TEMPLATE_DIR, OverlayRefused,  # noqa: E402
                         RenderError, RulesError, load_overlay, load_upstream, merge, render)

OVERLAY_REL = ".sdlc/overlay.yaml"
HOOK_MARKER = "# ai-native-sdlc-kit: pre-push hook"  # the first comment line of install.sh's hook
DEFAULT_RULES = RULES_DIR / "upstream.yaml"


@dataclass
class Change:
    path: str
    old: str | None
    new: str
    mode: str  # create | update | propose | unchanged


def _read(p: Path) -> str | None:
    return p.read_text(encoding="utf-8") if p.exists() else None


def _plan_file(root: Path, rel: str, new: str, owned: bool) -> Change:
    """owned: adopt wrote this file and nobody changed it since, so it may update it."""
    old = _read(root / rel)
    if old is None:
        return Change(rel, None, new, "create")
    if old == new:
        return Change(rel, old, new, "unchanged")
    if owned:
        return Change(rel, old, new, "update")
    sib = rel + ".sdlc-proposed"
    sib_old = _read(root / sib)
    return Change(sib, sib_old, new, "unchanged" if sib_old == new else "propose")


def plan(target: Path, rules_path: Path):
    values = infer(target)
    if not values["project_root"].is_set:
        return None, f"cannot-measure: {values['project_root'].reason}", 2
    root = Path(values["project_root"].value)
    if not rules_path.exists():
        return None, (f"cannot-measure: no rules at {rules_path}; the kit is incomplete, "
                      "so nothing can be rendered"), 2
    up_bytes = rules_path.read_bytes()
    ov_path = root / OVERLAY_REL
    ov_bytes = ov_path.read_bytes() if ov_path.exists() else None
    try:
        upstream = load_upstream(up_bytes.decode("utf-8"))
        overlay = load_overlay(ov_bytes.decode("utf-8")) if ov_bytes is not None else None
        rules = merge(upstream, overlay)
        rendered = render(rules, values)
    except OverlayRefused as exc:
        return None, f"{exc}. Nothing was written.", 1
    except (RulesError, RenderError) as exc:
        return None, f"refused: {exc}. Nothing was written.", 1

    old_rec, _ = edition.load(root)
    old_files = (old_rec or {}).get("files", {})

    def owned(rel: str) -> bool:
        cur = root / rel
        return rel in old_files and cur.exists() and edition.sha256(cur.read_bytes()) == old_files[rel]

    changes: list[Change] = []
    agents = _plan_file(root, "AGENTS.md", rendered.text, owned("AGENTS.md"))
    changes.append(agents)

    pointer = (TEMPLATE_DIR / "CLAUDE.pointer.md").read_text(encoding="utf-8")
    claude_old = _read(root / "CLAUDE.md")
    if claude_old is None or claude_old == pointer:
        claude = _plan_file(root, "CLAUDE.md", pointer, True)
    elif "AGENTS.md" in claude_old:
        claude = Change("CLAUDE.md", claude_old, claude_old, "unchanged")
    else:
        claude = _plan_file(root, "CLAUDE.md", claude_old.rstrip("\n") + "\n\n" + pointer, False)
    changes.append(claude)

    if ov_bytes is None:
        name = values["project_name"]
        project = " ".join(str(name.value).split()) if name.is_set else root.name
        starter = (TEMPLATE_DIR / "overlay.yaml").read_text(encoding="utf-8").replace("[[project]]", project)
        load_overlay(starter)  # the starter must parse as an empty overlay
        changes.append(Change(OVERLAY_REL, None, starter, "create"))
        ov_bytes = starter.encode("utf-8")  # the record describes the tree as it will be

    skipped = list(rendered.skipped)
    final = {}
    for name, ch in (("AGENTS.md", agents), ("CLAUDE.md", claude)):
        final[name] = ch.new if ch.path == name else _read(root / name)
    waiting = sorted({ch.path for ch in changes if ch.path.endswith(".sdlc-proposed")}
                     | {f"{n}.sdlc-proposed" for n in ("AGENTS.md", "CLAUDE.md")
                        if (root / f"{n}.sdlc-proposed").exists()})
    base_path = root / ratchet.BASELINE_REL
    old_base, bproblem = ratchet.load(base_path)
    if old_base is None and base_path.exists():
        skipped.append({"step": "ratchet", "reason": f"left as is: {bproblem}"})
    else:
        counts = doctor.ratchet_counts(root, final)
        if waiting:
            counts.pop("boot_bytes", None)
            skipped.append({"step": "ratchet boot_bytes", "reason": (
                f"not seeded or tightened while {', '.join(waiting)} waits for a person; "
                "merge it, then re-run adopt.py")})
        new_base, _notes = ratchet.update(old_base, counts)
        old_text = _read(base_path)
        new_text = ratchet.dumps(new_base)
        changes.append(Change(ratchet.BASELINE_REL, old_text, new_text,
                              "unchanged" if old_text == new_text else ("create" if old_text is None else "update")))

    cmds, why = label_commands(values["remote"].value)
    skipped.append({"step": "labels", "reason": why or (
        f"adopt never calls the issue tracker; `python3 -m sdlc.labels .` prints {len(cmds)} commands")})

    files = {}
    for ch in changes:
        if ch.path in ("AGENTS.md", "CLAUDE.md") and (ch.mode in ("create", "update") or (
                ch.mode == "unchanged" and (owned(ch.path) or (ch.path == "AGENTS.md" and GENERATED_MARKER in ch.new
                                                              and ch.new == rendered.text)))):
            files[ch.path] = ch.new
    proposed = [ch.path for ch in changes if ch.path.endswith(".sdlc-proposed")]
    rec = edition.build(kit=edition.kit_identity(KIT), upstream_bytes=up_bytes, overlay_bytes=ov_bytes,
                        rule_ids=rendered.rule_ids, keep_ids=rendered.keep_ids, anchors=rendered.anchors,
                        inferred=values, files=files, proposed=proposed, skipped=skipped, root=root)
    rec_old_text = _read(root / edition.EDITION_REL)
    rec_text = edition.dumps(rec)
    changes.append(Change(edition.EDITION_REL, rec_old_text, rec_text,
                          "unchanged" if rec_old_text == rec_text else ("create" if rec_old_text is None else "update")))
    return {"root": root, "values": values, "changes": changes, "skipped": skipped}, "", 0


def show(p: dict) -> str:
    out = [f"adopt: {p['root']}", "", "inferred:"]
    for k, v in p["values"].items():
        out.append(f"  {k:15} {v.value if v.is_set else 'unset'}  ({v.source or v.reason})")
    pending = [c for c in p["changes"] if c.mode != "unchanged"]
    out.append("")
    for c in pending:
        label = {"create": "new file", "update": "update", "propose": "proposed (existing file kept)"}[c.mode]
        out.append(f"--- {c.path}: {label}")
        out.extend(l.rstrip("\n") for l in difflib.unified_diff(
            (c.old or "").splitlines(True), c.new.splitlines(True),
            fromfile=f"a/{c.path}" if c.old is not None else "/dev/null", tofile=f"b/{c.path}"))
    out.append("skipped:")
    out.extend(f"  {s['step']}: {s['reason']}" for s in p["skipped"])
    return "\n".join(out)


def write(p: dict) -> list[str]:
    done = []
    for c in p["changes"]:
        if c.mode == "unchanged":
            continue
        dest = p["root"] / c.path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(c.new, encoding="utf-8")
        done.append(c.path)
    return done


def main(argv: list[str] | None = None) -> int:
    first, _, rest = __doc__.partition("\n")
    ap = argparse.ArgumentParser(prog="adopt.py", description=first, epilog=rest,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target", nargs="?", default=".", help="the repository to adopt (default: .)")
    ap.add_argument("--yes", action="store_true", help="write the plan without asking")
    ap.add_argument("--rules", default=str(DEFAULT_RULES), help="upstream rules file (default: the kit's own)")
    a = ap.parse_args(argv)
    p, msg, code = plan(Path(a.target), Path(a.rules))
    if p is None:
        print(msg)
        return code
    print(show(p))
    pending = [c for c in p["changes"] if c.mode != "unchanged"]
    if not pending:
        print("\nnothing to write: the adoption is current.")
    else:
        yes = a.yes
        if not yes and sys.stdin.isatty():
            yes = input(f"\nwrite {len(pending)} files? [y/N] ").strip().lower() in ("y", "yes")
        if not yes:
            print(f"\ndry run: nothing written. Re-run with --yes to write {len(pending)} files.")
            return 0
        print("\nwrote: " + ", ".join(write(p)))
    print("\ndoctor:")
    readings = doctor.run(p["root"])
    print(doctor.format_screen(readings))
    print(f"verdict: {verdict_line(readings)}")
    print("\n" + next_step(a.target, p["root"]))
    return verdict(readings)[1]


def next_step(target: str, root: Path) -> str:
    """The closing lines: the hook is how push-on-green and stop classes are enforced here."""
    run = f"{shlex.quote(str(KIT / 'install.sh'))} {shlex.quote(str(root))} --hook"
    hooks = doctor._hooks_dir(root)
    hook = hooks / "pre-push" if hooks is not None else None
    if hook is not None and hook.is_file() and HOOK_MARKER in hook.read_text(errors="replace").splitlines():
        return ("hook: the kit's pre-push hook is installed (push-on-green and stop classes). "
                f"To upgrade it: {run}")
    return (f"next: ./install.sh {shlex.quote(target)} --hook, from the kit, for push-on-green and stop "
            f"classes. Here:\n  {run}\nIt writes the pre-push hook, plus .sdlc/stop-paths and "
            ".sdlc/digest.py when absent, and never AGENTS.md. The hook blocks a push that sends a "
            "stop-class commit with no approval by someone other than its author, then runs your tests "
            "on the tip.")

if __name__ == "__main__":
    sys.exit(main())
