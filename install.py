#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""install.py: copy the kit's prose templates into a target repository.

    python3 install.py <target-repo>           # idempotent
    python3 install.py <target-repo> --force   # overwrite files that differ
    ./install.sh <target-repo>                 # the same, shell wrapper

What it copies, found by glob so new templates need no code change:
  templates/*.md                   -> <target>/  (AGENTS.md, CLAUDE.md, ...)
  templates/.claude/commands/*.md  -> <target>/.claude/commands/

It reads only the templates/ folder beside this file and makes no network
call. Re-running with no changes writes nothing and says so. A file that is
byte-identical is reported unchanged. A file that differs (you customised it)
is left alone and reported, unless --force is given. It never deletes.

This is the prose path. For the tool path (infer the repo, render a one-page
AGENTS.md from rules as data, and grade it with the doctor), see adopt.py and
sdlc/README.md. Both write AGENTS.md, so pick one owner for that file.
"""
from __future__ import annotations

import argparse
import filecmp
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE / "templates"
SKIP_NAMES = {"README.md"}  # notes about the templates, not templates
# Routines the kit renamed. Old copies in a target are reported, never deleted.
RENAMED = {".claude/commands/sub-qb.md": ".claude/commands/coordinator.md"}  # kit-check: allow-retired-term


def template_files(templates: Path = TEMPLATES) -> list[Path]:
    """Every installable template, sorted. [] when templates/ is absent."""
    if not templates.is_dir():
        return []
    out = sorted(p for p in templates.glob("*.md") if p.is_file() and p.name not in SKIP_NAMES)
    commands = templates / ".claude" / "commands"
    if commands.is_dir():
        out.extend(sorted(p for p in commands.glob("*.md") if p.is_file()))
    return out


def install(target: Path, force: bool = False, templates: Path = TEMPLATES) -> dict:
    """Copy template files into target.

    Returns {'written', 'unchanged', 'kept', 'renamed'} (paths relative to
    templates/), plus 'note' when there is nothing to install.
    """
    result = {"written": [], "unchanged": [], "kept": [], "renamed": []}
    files = template_files(templates)
    if not files:
        result["note"] = f"no templates found under {templates}; nothing to install"
        return result
    target = Path(target)
    if not target.is_dir():
        result["note"] = f"{target} is not a directory; nothing installed"
        return result
    for src in files:
        rel = src.relative_to(templates)
        dest = target / rel
        if dest.exists():
            if dest.is_file() and filecmp.cmp(src, dest, shallow=False):
                result["unchanged"].append(str(rel))
                continue
            if not force:
                result["kept"].append(str(rel))
                continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name(dest.name + ".sdlc-tmp")
        shutil.copyfile(src, tmp)
        tmp.replace(dest)  # whole file or nothing
        result["written"].append(str(rel))
    shipped = {str(p.relative_to(templates)) for p in files}
    for old, new in RENAMED.items():
        if (target / old).exists() and new in shipped:
            result["renamed"].append((old, new))
    return result


def main(argv: list[str] | None = None) -> int:
    first, _, rest = __doc__.partition("\n")
    ap = argparse.ArgumentParser(prog="install.py", description=first, epilog=rest,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target", type=Path, help="path to the repository to install into")
    ap.add_argument("--force", action="store_true", help="overwrite existing files that differ from the template")
    args = ap.parse_args(argv)

    r = install(args.target, force=args.force)
    if "note" in r:
        print(f"install: {r['note']}")
        return 1 if "not a directory" in r["note"] else 0
    for w in r["written"]:
        print(f"  wrote      {w}")
    for s in r["unchanged"]:
        print(f"  unchanged  {s}")
    for k in r["kept"]:
        print(f"  kept       {k}  (yours differs; re-run with --force to overwrite)")
    for old, new in r["renamed"]:
        print(f"  note       {old} is now {new}; the old file was left in place")
    print(f"install: {len(r['written'])} written, {len(r['unchanged'])} unchanged, "
          f"{len(r['kept'])} kept (differs, no --force)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
