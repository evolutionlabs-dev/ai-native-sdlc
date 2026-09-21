#!/usr/bin/env python3
"""install.py — drops the kit's CLAUDE.md + slash commands into a target repo.

    python -m sdlc_kit.install <target-repo>          # idempotent
    python -m sdlc_kit.install <target-repo> --force  # overwrite files that differ
    ./install.sh <target-repo>                         # same thing, shell wrapper

Works from inside an unzipped kit with NO surrounding repo — it reads
`templates/` sitting next to this file, not anything from the factory repo
this kit was built from.

IDEMPOTENT: re-running with no changes writes nothing and says so. An
existing file that is byte-identical to the template is left alone and
reported unchanged; an existing file that DIFFERS is left alone and
reported (never silently overwritten) unless `--force` is given. Each file
is copied whole or not at all — no partial writes.
"""
from __future__ import annotations

import argparse
import filecmp
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE / "templates"


def _template_files() -> list[Path]:
    """CLAUDE.md and everything under .claude/commands/, relative to
    templates/. Returns [] (never raises) when templates/ doesn't exist —
    the sibling lane's kit/templates/ may not have shipped yet, and a
    missing template directory is "nothing to install", not an error."""
    if not TEMPLATES.is_dir():
        return []
    out: list[Path] = []
    claude_md = TEMPLATES / "CLAUDE.md"
    if claude_md.is_file():
        out.append(claude_md)
    commands_dir = TEMPLATES / ".claude" / "commands"
    if commands_dir.is_dir():
        out.extend(sorted(p for p in commands_dir.rglob("*") if p.is_file()))
    return out


def install(target: Path, force: bool = False) -> dict:
    """Copy template files into `target`.

    Returns {'written': [...], 'skipped': [...], 'would_overwrite': [...]}
    (paths relative to templates/), or {'note': str} when there is nothing
    to install at all.
    """
    templates = _template_files()
    if not templates:
        return {"written": [], "skipped": [], "would_overwrite": [],
                "note": f"no templates found under {TEMPLATES} — nothing to install "
                        "(templates/ is owned by a sibling build and may not have "
                        "shipped in this kit yet)"}

    target = Path(target)
    written, skipped, would_overwrite = [], [], []
    for src in templates:
        rel = src.relative_to(TEMPLATES)
        dest = target / rel
        if dest.exists():
            if dest.is_file() and filecmp.cmp(src, dest, shallow=False):
                skipped.append(str(rel))
                continue
            if not force:
                would_overwrite.append(str(rel))
                continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
        written.append(str(rel))

    return {"written": written, "skipped": skipped, "would_overwrite": would_overwrite}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target", type=Path, help="path to the repo to install into")
    ap.add_argument("--force", action="store_true",
                     help="overwrite existing files that differ from the template")
    args = ap.parse_args(argv)

    result = install(args.target, force=args.force)
    if "note" in result:
        print(result["note"])
        return 0

    for w in result["written"]:
        print(f"  wrote      {w}")
    for s in result["skipped"]:
        print(f"  unchanged  {s}  (already installed, identical)")
    for d in result["would_overwrite"]:
        print(f"  SKIPPED    {d}  (exists and differs — rerun with --force to overwrite)")
    print(f"install: {len(result['written'])} written, {len(result['skipped'])} unchanged, "
          f"{len(result['would_overwrite'])} left alone (differs, no --force)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
