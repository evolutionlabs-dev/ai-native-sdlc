#!/usr/bin/env python3
"""build_dist.py: build the kit's release zip, deterministically.

Writes `dist/ai-native-sdlc-<VERSION>.zip` and `dist/SHA256SUMS`.

What ships is exactly what git tracks (`git ls-files`), minus dist/ itself:
an untracked file never ships, and a tree that is not a git work tree is
refused loudly. That includes scripts/ and tests/, so the kit can check
itself from the zip, the opt-in modules under templates/modules/, plus the
CI workflow, pyproject.toml and .gitattributes; the build refuses when any
of those is not tracked.

The same tree always gives the same bytes: entries are sorted, every entry
carries the fixed timestamp 2026-12-10 00:00:00, permissions are fixed by
content (0755 for `*.sh` and any file starting with `#!`, 0644 for
everything else), and entries are stored uncompressed so no zlib version
can change the output. .gitattributes (`* text eol=lf`) keeps line endings
the same on every checkout.

It never deletes anything. Files from older releases left in dist/ are
reported, and a maintainer removes them with `git rm`.

    python scripts/build_dist.py            # build into dist/
    python scripts/build_dist.py --check    # rebuild in a temp dir, compare to dist/
                                            # (exit 2, cannot-measure, outside a git clone:
                                            # an unzipped release cannot rebuild itself)
    python scripts/build_dist.py --root DIR --out DIR

Stdlib only.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

FIXED_TIME = (2026, 12, 10, 0, 0, 0)
EXCLUDE_DIRS = ("dist/",)
SKIP_DIRS = {"__pycache__", ".pytest_cache", ".mypy_cache", ".git"}
SKIP_NAMES = {".DS_Store", "Thumbs.db"}
SKIP_SUFFIXES = {".pyc", ".pyo"}
REQUIRED_FILES = ["VERSION", "README.md", "pyproject.toml", ".gitattributes", ".github/workflows/ci.yml"]
REQUIRED_DIRS = ["templates/", "templates/modules/", "docs/", "sdlc/", "scripts/", "tests/"]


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


def _keep(relpath: str) -> bool:
    parts = relpath.split("/")
    name = parts[-1]
    return (not relpath.startswith(EXCLUDE_DIRS) and not any(p in SKIP_DIRS for p in parts[:-1])
            and name not in SKIP_NAMES and os.path.splitext(name)[1] not in SKIP_SUFFIXES)


def in_work_tree(root: Path) -> bool:
    """True when git runs and root is the top of a git work tree (a clone of the kit).
    An unzipped release, even one unzipped inside another repository, is not."""
    try:
        cp = subprocess.run(["git", "-C", str(root), "rev-parse", "--show-toplevel"],
                            capture_output=True, text=True, timeout=60, check=False)
    except (OSError, subprocess.SubprocessError):
        return False
    return cp.returncode == 0 and Path(cp.stdout.strip()).resolve() == Path(root).resolve()


def tracked(root: Path) -> list[str]:
    """Every file git tracks under root, as POSIX paths relative to root. Refuses outside a work tree."""
    try:
        top = subprocess.run(["git", "-C", str(root), "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, timeout=60, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"build_dist: cannot run git ({exc}); the release is built from git ls-files")
    if top.returncode != 0:
        raise SystemExit(f"build_dist: {root} is not a git work tree; the release is built from "
                         "git ls-files, so nothing was built")
    if Path(top.stdout.strip()).resolve() != root.resolve():
        raise SystemExit(f"build_dist: {root} is inside the git work tree {top.stdout.strip()}, "
                         "not its top; run from the kit's own checkout")
    cp = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--cached"],
                        capture_output=True, timeout=60, check=False)
    if cp.returncode != 0:
        raise SystemExit("build_dist: git ls-files failed: " + cp.stderr.decode("utf-8", "replace").strip())
    return sorted({n for n in cp.stdout.decode("utf-8").split("\0") if n})


def shippable(root: Path) -> list[str]:
    """Relative POSIX paths of every file the release ships, sorted."""
    files = [f for f in tracked(root) if _keep(f)]
    gone = [f for f in files if not (root / f).is_file()]
    if gone:
        raise SystemExit("build_dist: tracked but missing from the work tree: " + ", ".join(gone))
    have = set(files)
    missing = [f for f in REQUIRED_FILES if f not in have]
    missing += [d for d in REQUIRED_DIRS if not any(f.startswith(d) for f in files)]
    if missing:
        raise SystemExit("build_dist: required input(s) not tracked by git: " + ", ".join(missing))
    return files


def mode_for(relpath: str, data: bytes = b"") -> int:
    return 0o755 if relpath.endswith(".sh") or data.startswith(b"#!") else 0o644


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
            data = (root / relpath).read_bytes()
            info = zipfile.ZipInfo(prefix + relpath, date_time=FIXED_TIME)
            info.create_system = 3  # unix, so the mode bits below are honoured
            info.external_attr = (0o100000 | mode_for(relpath, data)) << 16
            info.compress_type = zipfile.ZIP_STORED
            zf.writestr(info, data)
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
        if not in_work_tree(root):
            print("build_dist --check: cannot-measure: clone only (the release is built from git ls-files, "
                  f"and {root} is not a git work tree)")
            return 2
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
            print(f"note: dist/{s} is not built by this version; a maintainer must git rm it")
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
        print(f"note: dist/{s} is from another release; never deleted here, a maintainer must git rm it")
    return 0


if __name__ == "__main__":
    sys.exit(main())
