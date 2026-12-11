#!/usr/bin/env python3
"""build_dist.py: build the kit's release zip, deterministically.

Writes `dist/ai-native-sdlc-<VERSION>.zip` and `dist/SHA256SUMS`. dist/ is
not committed: the release workflow builds it on a version tag and attaches
both files to a GitHub Release. Build it locally the same way.

What ships is exactly what git tracks (`git ls-files`), minus dist/ itself:
an untracked file never ships, and a tree that is not a git work tree is
refused loudly. That includes scripts/ and tests/, so the kit can check
itself from the zip, the opt-in modules under templates/modules/, plus
LICENSE, the CI workflow, pyproject.toml and .gitattributes; the build
refuses when any of those is not tracked.

The same tree always gives the same bytes: entries are sorted, every entry
carries the fixed timestamp 2026-12-10 00:00:00, permissions are fixed by
content (0755 for `*.sh` and any file starting with `#!`, 0644 for
everything else), and entries are stored uncompressed so no zlib version
can change the output. .gitattributes (`* text eol=lf`) keeps line endings
the same on every checkout.

`--check` proves the build, without a committed dist/. It builds twice in
temp dirs and the two must match byte for byte. Then the zip must hold
every shipped file, and only those, each with the bytes in the tree, and
SHA256SUMS must name the zip with its digest. It never writes to dist/.

It never deletes anything. Files from older releases left in dist/ are
reported, and you remove them by hand.

    python scripts/build_dist.py            # build into dist/
    python scripts/build_dist.py --check    # build twice in temp dirs and verify
                                            # (exit 1 on breach; exit 2, cannot-measure,
                                            # outside a git clone: an unzipped release
                                            # cannot rebuild itself)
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
REQUIRED_FILES = ["VERSION", "README.md", "LICENSE", "pyproject.toml", ".gitattributes", ".github/workflows/ci.yml"]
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


def verify(root: Path, zpath: Path, sums: Path) -> list[str]:
    """Problems with one build: the zip must hold every shipped file, and only those,
    each with the bytes in the tree, and SHA256SUMS must name the zip with its digest."""
    version = read_version(root)
    prefix = f"ai-native-sdlc-{version}/"
    want = shippable(root)
    problems: list[str] = []
    try:
        with zipfile.ZipFile(zpath) as zf:
            got = {i.filename: zf.read(i) for i in zf.infolist() if not i.is_dir()}
    except zipfile.BadZipFile:
        return [f"{zpath.name} is not a readable zip"]
    for f in want:
        data = got.pop(prefix + f, None)
        if data is None:
            problems.append(f"{f} is shipped but missing from the zip")
        elif data != (root / f).read_bytes():
            problems.append(f"{f} in the zip differs from the tree")
    problems += [f"{n} is in the zip but is not a shipped file" for n in sorted(got)]
    digest = hashlib.sha256(zpath.read_bytes()).hexdigest()
    if sums.read_text(encoding="utf-8") != f"{digest}  {zpath.name}\n":
        problems.append(f"SHA256SUMS does not name {zpath.name} with its digest")
    return problems


def check(root: Path) -> tuple[str, list[str]]:
    """(state, lines). The state is clear, breach or cannot-measure, as the kit's gates use."""
    if not in_work_tree(root):
        return "cannot-measure", [f"clone only (the release is built from git ls-files, "
                                  f"and {root} is not a git work tree)"]
    version = read_version(root)
    try:
        with tempfile.TemporaryDirectory() as td:
            z1, s1, files = build(root, Path(td) / "a")
            z2, s2, _ = build(root, Path(td) / "b")
            problems = []
            if z1.read_bytes() != z2.read_bytes():
                problems.append(f"two builds of {z1.name} differ: the build is not deterministic")
            if s1.read_bytes() != s2.read_bytes():
                problems.append("two builds wrote different SHA256SUMS")
            problems += verify(root, z1, s1)
            digest = s1.read_text(encoding="utf-8").split()[0]
    except SystemExit as exc:  # build() refuses loudly; under --check that is a breach
        return "breach", [str(exc)]
    if problems:
        return "breach", problems
    return "clear", [f"{zip_name(version)} builds the same twice and holds the {len(files)} "
                     f"shipped files; sha256 {digest}"]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build the kit's release zip deterministically.")
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent), help="kit tree")
    ap.add_argument("--out", help="output folder (default: <root>/dist)")
    ap.add_argument("--check", action="store_true",
                    help="build twice in temp dirs, prove the builds match and the zip holds the shipped files")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    dist = Path(args.out).resolve() if args.out else root / "dist"

    if args.check:
        state, lines = check(root)
        if state == "cannot-measure":
            print(f"build_dist --check: cannot-measure: {lines[0]}")
            return 2
        if state == "breach":
            for line in lines:
                print(f"BREACH  {line}")
            print("build_dist --check: the release build is not reproducible from the tracked tree")
            return 1
        print(f"CLEAR   {lines[0]}")
        return 0

    zpath, sums, files = build(root, dist)
    digest = sums.read_text(encoding="utf-8").split()[0]
    print(f"built {zpath} ({len(files)} files, {zpath.stat().st_size} bytes)")
    print(f"sha256 {digest}")
    for s in stale_files(dist, read_version(root)):
        print(f"note: dist/{s} is from another release; never deleted here, remove it by hand")
    return 0


if __name__ == "__main__":
    sys.exit(main())
