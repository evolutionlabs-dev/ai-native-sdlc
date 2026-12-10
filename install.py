#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""install.py: copy the kit's prose templates and guides into a target repository.

    python3 install.py <target-repo>                       # idempotent
    python3 install.py <target-repo> --commands-dir <dir>  # routines elsewhere
    python3 install.py <target-repo> --force               # overwrite files that differ
    python3 install.py <target-repo> --check               # write nothing; fail while placeholders remain
    ./install.sh <target-repo>                             # the same, shell wrapper

What it copies, found by glob so new files need no code change:
  templates/*.md                   -> <target>/  (AGENTS.md, CLAUDE.md, ...)
  templates/.claude/commands/*.md  -> <target>/<commands-dir>/
                                      (default .claude/commands, where Claude
                                      Code looks; pass --commands-dir for the
                                      folder another tool reads prompts from)
  docs/*.md                        -> <target>/docs/ai-native-sdlc/
                                      (the guides the installed files cite)

It reads only the templates/ and docs/ folders beside this file and makes
no network call. Re-running with no changes writes nothing and says so. A
file that is byte-identical is reported unchanged. A file that differs (you
customised it) is left alone and reported, unless --force is given. It never
deletes.

After installing, it lists every distinct {{PLACEHOLDER}} still unfilled in
the installed templates, with a pointer to the table that explains each one
in docs/ai-native-sdlc/getting-started.md.

--check writes nothing. It reads the installed files and exits 0 when no
placeholder is left (clear), 1 while any remain (breach), and 2 when the
target has no installed AGENTS.md to read (cannot-measure). Put it in CI.

A repository already adopted with adopt.py (it has .sdlc/edition.json) is
refused, because both paths write AGENTS.md; pass --force to switch paths
on purpose.

Exit: 0 installed (or nothing to do); 1 the target is not a directory,
--commands-dir leaves the target, or the target was adopted with adopt.py;
2 the kit is incomplete (no templates/ or no docs/), so nothing was installed.

This is the prose path. For the tool path (infer the repo, render a one-page
AGENTS.md from rules as data, and grade it with the doctor), see adopt.py and
sdlc/README.md. Both write AGENTS.md, so pick one owner for that file.
"""
from __future__ import annotations

import argparse
import filecmp
import re
import shutil
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE / "templates"
DOCS = HERE / "docs"
DEFAULT_COMMANDS_DIR = ".claude/commands"
DOCS_DEST = "docs/ai-native-sdlc"
GUIDE = DOCS_DEST + "/getting-started.md"
SKIP_NAMES = {"README.md"}  # notes about the templates, not templates
# Routines the kit renamed. Old copies in a target are reported, never deleted.
RENAMED = {"sub-qb.md": "coordinator.md"}  # kit-check: allow-retired-term
PLACEHOLDER_RE = re.compile(r"\{\{([A-Z][A-Z0-9_]*)\}\}")


def template_files(templates: Path = TEMPLATES) -> list[Path]:
    """Every installable template, sorted. [] when templates/ is absent."""
    if not templates.is_dir():
        return []
    out = sorted(p for p in templates.glob("*.md") if p.is_file() and p.name not in SKIP_NAMES)
    commands = templates / ".claude" / "commands"
    if commands.is_dir():
        out.extend(sorted(p for p in commands.glob("*.md") if p.is_file()))
    return out


def doc_files(docs: Path = DOCS) -> list[Path]:
    """Every guide to copy, sorted. [] when docs/ is absent."""
    if not docs.is_dir():
        return []
    return sorted(p for p in docs.glob("*.md") if p.is_file())


def _commands_dir(value: str) -> str | None:
    """A relative POSIX path inside the target, or None when it would leave it."""
    p = PurePosixPath(value.replace("\\", "/"))
    if p.is_absolute() or ".." in p.parts or re.match(r"^[A-Za-z]:", value):
        return None
    s = str(p)
    return "" if s == "." else s


def plan(templates: Path, docs: Path, commands_dir: str) -> list[tuple[Path, str, str]]:
    """(source, destination relative to the target, kind) for every file."""
    out = []
    commands = templates / ".claude" / "commands"
    for src in template_files(templates):
        if src.parent == commands:
            dest = str(PurePosixPath(commands_dir) / src.name) if commands_dir else src.name
        else:
            dest = src.relative_to(templates).as_posix()
        out.append((src, dest, "template"))
    for src in doc_files(docs):
        out.append((src, f"{DOCS_DEST}/{src.name}", "guide"))
    return out


def unfilled(target: Path, rels: list[str]) -> dict[str, list[str]]:
    """Placeholder name -> installed files that still hold it."""
    found: dict[str, list[str]] = {}
    for rel in rels:
        p = target / rel
        try:
            text = p.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for name in sorted(set(PLACEHOLDER_RE.findall(text))):
            found.setdefault(name, []).append(rel)
    return dict(sorted(found.items()))


def install(target: Path, force: bool = False, templates: Path = TEMPLATES, docs: Path = DOCS,
            commands_dir: str = DEFAULT_COMMANDS_DIR) -> dict:
    """Copy templates and guides into target.

    Returns {'written', 'unchanged', 'kept', 'renamed', 'unfilled'} (paths
    relative to the target), plus 'note' and 'code' when nothing was installed.
    """
    result = {"written": [], "unchanged": [], "kept": [], "renamed": [], "unfilled": {}}
    missing = []
    if not template_files(templates):
        missing.append(f"no templates found under {templates}")
    if not doc_files(docs):
        missing.append(f"no guides found under {docs}")
    if missing:
        result.update(note="; ".join(missing) + "; the kit is incomplete, so nothing was installed", code=2)
        return result
    target = Path(target)
    if not target.is_dir():
        result.update(note=f"{target} is not a directory; nothing installed", code=1)
        return result
    cdir = _commands_dir(commands_dir)
    if cdir is None:
        result.update(note=f"--commands-dir {commands_dir} must be a relative path inside the target; "
                           "nothing installed", code=1)
        return result
    if (target / ".sdlc" / "edition.json").exists() and not force:
        result.update(note=f"{target} was adopted with adopt.py (.sdlc/edition.json), and both paths "
                           "write AGENTS.md; pick one owner. Edit .sdlc/overlay.yaml and re-run adopt.py, "
                           "or pass --force to switch to the prose path on purpose. Nothing installed", code=1)
        return result
    files = plan(templates, docs, cdir)
    for src, rel, _kind in files:
        dest = target / rel
        if dest.exists():
            if dest.is_file() and filecmp.cmp(src, dest, shallow=False):
                result["unchanged"].append(rel)
                continue
            if not force or not dest.is_file():
                result["kept"].append(rel)
                continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name(dest.name + ".sdlc-tmp")
        shutil.copyfile(src, tmp)
        tmp.replace(dest)  # whole file or nothing
        result["written"].append(rel)
    shipped = {PurePosixPath(rel).name for _, rel, kind in files if kind == "template"}
    for old, new in RENAMED.items():
        old_rel = str(PurePosixPath(cdir) / old) if cdir else old
        new_rel = str(PurePosixPath(cdir) / new) if cdir else new
        if (target / old_rel).exists() and new in shipped:
            result["renamed"].append((old_rel, new_rel))
    installed = [rel for _, rel, kind in files if kind == "template"
                 and rel in set(result["written"]) | set(result["unchanged"])]
    result["unfilled"] = unfilled(target, installed)
    return result


def check(target: Path, templates: Path = TEMPLATES, docs: Path = DOCS,
          commands_dir: str = DEFAULT_COMMANDS_DIR) -> tuple[str, dict[str, list[str]]]:
    """Read-only: ('clear' | 'breach' | 'cannot-measure', unfilled placeholders)."""
    target = Path(target)
    cdir = _commands_dir(commands_dir)
    if not (target / "AGENTS.md").is_file() or cdir is None:
        return "cannot-measure", {}
    rels = [rel for _, rel, kind in plan(templates, docs, cdir)
            if kind == "template" and (target / rel).is_file()]
    found = unfilled(target, rels)
    return ("breach" if found else "clear"), found


def main(argv: list[str] | None = None) -> int:
    first, _, rest = __doc__.partition("\n")
    ap = argparse.ArgumentParser(prog="install.py", description=first, epilog=rest,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target", type=Path, help="path to the repository to install into")
    ap.add_argument("--force", action="store_true", help="overwrite existing files that differ from the kit's")
    ap.add_argument("--commands-dir", default=DEFAULT_COMMANDS_DIR, metavar="DIR",
                    help=f"where the routines go, relative to the target (default: {DEFAULT_COMMANDS_DIR})")
    ap.add_argument("--check", action="store_true",
                    help="write nothing; exit 1 while any placeholder is unfilled in the installed files")
    args = ap.parse_args(argv)

    if args.check:
        state, found = check(args.target, commands_dir=args.commands_dir)
        if state == "cannot-measure":
            print(f"install --check: cannot-measure: no installed AGENTS.md in {args.target} to read")
            return 2
        for name, where in found.items():
            print(f"  {{{{{name}}}}}  " + ", ".join(where))
        print(f"install --check: {state}: {len(found)} placeholder(s) unfilled"
              + (f" (see {GUIDE})" if found else ""))
        return 1 if found else 0

    r = install(args.target, force=args.force, commands_dir=args.commands_dir)
    if "note" in r:
        print(f"install: {r['note']}")
        return r["code"]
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
    if r["unfilled"]:
        print(f"\n{len(r['unfilled'])} placeholders to fill (each is explained in the table in {GUIDE}):")
        width = max(len(n) for n in r["unfilled"]) + 4
        for name, where in r["unfilled"].items():
            print(f"  {{{{{name}}}}}".ljust(width + 2) + "  " + ", ".join(where))
    else:
        print("\nno unfilled placeholders in the installed templates.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
