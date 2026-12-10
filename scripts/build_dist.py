#!/usr/bin/env python3
"""build_dist.py: build the kit's release zip, deterministically.

Writes `dist/ai-native-sdlc-<VERSION>.zip` and `dist/SHA256SUMS`. The same
tree always gives the same bytes: entries are sorted, every entry carries
the fixed timestamp 2026-12-10 00:00:00, permissions are fixed by file type
(0755 for shell scripts, 0644 for everything else), and entries are stored
uncompressed so no zlib version can change the output.

It never deletes anything. Files from older releases left in dist/ are
reported, and a person removes them with `git rm`.

    python scripts/build_dist.py            # build into dist/
    python scripts/build_dist.py --check    # rebuild in a temp dir, compare to dist/
    python scripts/build_dist.py --root DIR --out DIR

Stdlib only.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import sys
import tempfile
import zipfile
from pathlib import Path

FIXED_TIME = (2026, 12, 10, 0, 0, 0)
SHIP_DIRS = ["templates", "docs", "sdlc"]
SHIP_FILES = [
    "adopt.py", "LICENSE-MIT.txt", "LICENSE-DECISION.md", "README.md",
    "CHANGELOG.md", "CONTRIBUTING.md", "VERSION", "AGENTS.md",
]
SHIP_GLOBS = ["install.*"]
SKIP_DIRS = {"__pycache__", ".pytest_cache", ".mypy_cache", ".git"}
SKIP_NAMES = {".DS_Store", "Thumbs.db"}
SKIP_SUFFIXES = {".pyc", ".pyo"}
REQUIRED = ["VERSION", "README.md", "templates"]


def zip_name(version: str) -> str:
    return f"ai-native-sdlc-{version}.zip"


def read_version(root: Path) -> str:
    vfile = root / "VERSION"
    if not vfile.is_file():
        raise SystemExit("build_dist: VERSION is missing; cannot name the release")
    version = vfile.read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise SystemExit(f"build_dist: VERSION is not X.Y.Z: {version!r}")
    return version


def _keep(path: Path) -> bool:
    return path.name not in SKIP_NAMES and path.suffix not in SKIP_SUFFIXES


def shippable(root: Path) -> list[str]:
    """Relative POSIX paths of every file the release ships, sorted."""
    missing = [r for r in REQUIRED if not (root / r).exists()]
    if missing:
        raise SystemExit("build_dist: missing required input(s): " + ", ".join(missing))
    out: set[str] = set()
    for d in SHIP_DIRS:
        base = root / d
        if not base.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [n for n in dirnames if n not in SKIP_DIRS]
            for name in filenames:
                p = Path(dirpath) / name
                if p.is_file() and _keep(p):
                    out.add(p.relative_to(root).as_posix())
    for f in SHIP_FILES:
        if (root / f).is_file():
            out.add(f)
    for g in SHIP_GLOBS:
        for p in root.glob(g):
            if p.is_file() and _keep(p):
                out.add(p.relative_to(root).as_posix())
    return sorted(out)


def mode_for(relpath: str) -> int:
    return 0o755 if relpath.endswith(".sh") else 0o644


def build(root: Path, out_dir: Path) -> tuple[Path, Path, list[str]]:
    root = root.resolve()
    version = read_version(root)
    files = shippable(root)
    prefix = f"ai-native-sdlc-{version}/"
    out_dir.mkdir(parents=True, exist_ok=True)
    zpath = out_dir / zip_name(version)
    tmp = zpath.with_name(zpath.name + ".tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_STORED) as zf:
        for relpath in files:
            info = zipfile.ZipInfo(prefix + relpath, date_time=FIXED_TIME)
            info.create_system = 3  # unix, so the mode bits below are honoured
            info.external_attr = (0o100000 | mode_for(relpath)) << 16
            info.compress_type = zipfile.ZIP_STORED
            zf.writestr(info, (root / relpath).read_bytes())
    os.replace(tmp, zpath)
    digest = hashlib.sha256(zpath.read_bytes()).hexdigest()
    sums = out_dir / "SHA256SUMS"
    sums.write_text(f"{digest}  {zpath.name}\n", encoding="utf-8")
    return zpath, sums, files


def stale_files(dist: Path, version: str) -> list[str]:
    if not dist.is_dir():
        return []
    keep = {zip_name(version), "SHA256SUMS"}
    return sorted(p.name for p in dist.iterdir() if p.is_file() and p.name not in keep and not p.name.startswith("."))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build the kit's release zip deterministically.")
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent), help="kit tree")
    ap.add_argument("--out", help="output folder (default: <root>/dist)")
    ap.add_argument("--check", action="store_true", help="rebuild in a temp dir and compare to the committed dist/")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    dist = Path(args.out).resolve() if args.out else root / "dist"

    if args.check:
        version = read_version(root)
        with tempfile.TemporaryDirectory() as td:
            zpath, sums, files = build(root, Path(td))
            problems = []
            for built in (zpath, sums):
                committed = dist / built.name
                if not committed.is_file():
                    problems.append(f"dist/{built.name} is not committed")
                elif committed.read_bytes() != built.read_bytes():
                    problems.append(f"dist/{built.name} differs from a fresh build")
        for s in stale_files(dist, version):
            print(f"note: dist/{s} is not built by this version; the XO must git rm it")
        if problems:
            for p in problems:
                print(f"BREACH  {p}")
            print("build_dist --check: dist/ is stale; run python scripts/build_dist.py and commit dist/")
            return 1
        print(f"CLEAR   dist/ matches a fresh build of {version} ({len(files)} files)")
        return 0

    zpath, sums, files = build(root, dist)
    digest = sums.read_text(encoding="utf-8").split()[0]
    print(f"built {zpath} ({len(files)} files, {zpath.stat().st_size} bytes)")
    print(f"sha256 {digest}")
    for s in stale_files(dist, read_version(root)):
        print(f"note: dist/{s} is from another release; never deleted here, the XO must git rm it")
    return 0


if __name__ == "__main__":
    sys.exit(main())
