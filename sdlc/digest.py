# SPDX-License-Identifier: MIT
"""What landed on the default branch, for the human who did not watch it land.

    python3 -m sdlc digest <repo> [--since REF] [--stop-paths GLOB,...] [--branch NAME]

Lists the commits on the default branch since REF (default: the last 24
hours), one line each (short sha, subject, author), grouped by author.

At the top, "Needs you" lists every commit that a person should look at:

  * a commit carrying a ``Stop-Class:`` trailer (money, secrets, ...), and
  * a commit touching a path that matches a stop path glob. Stop paths come
    from ``--stop-paths`` or, when that is not given, from ``stop_paths:`` in
    ``.sdlc/overlay.yaml``. ``*`` matches within one folder, ``**`` across
    folders, and a glob with no ``/`` also matches a file name anywhere.

Then "Landed on green" lists the rest, with the counts. The digest does not
re-run the gate: it reports what the history says landed.

Read-only. Standard library and local, read-only git only.

States and exit codes:
  0  clear           nothing landed that needs you
  1  breach          at least one commit is in "Needs you"
  2  cannot-measure  no git, not a repository, no default branch, a bad
                     REF, or an overlay whose stop paths cannot be read

How much human review this saves is unmeasured. The digest shows what a
person would otherwise have to find; it does not measure that load.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

CLEAR, BREACH, CANNOT = "clear", "breach", "cannot-measure"
EXIT = {CLEAR: 0, BREACH: 1, CANNOT: 2}
OVERLAY_REL = ".sdlc/overlay.yaml"
TRAILER_RE = re.compile(r"^stop-class:\s*(.+?)\s*$", re.I | re.M)
RS, US = "\x1e", "\x1f"


@dataclass
class Commit:
    sha: str
    short: str
    author: str
    subject: str
    stop_classes: list = field(default_factory=list)
    stop_hits: list = field(default_factory=list)  # (path, glob)
    merge: bool = False
    files: list = field(default_factory=list)

    @property
    def flagged(self) -> bool:
        return bool(self.stop_classes or self.stop_hits)


class CannotMeasure(Exception):
    pass


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                              timeout=60, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise CannotMeasure(f"git could not run ({exc})")


def glob_re(glob: str) -> re.Pattern:
    """A path glob: * within one folder, ** across folders, ? one character, a trailing / a whole folder."""
    g = glob.strip().lstrip("/")
    if g.endswith("/"):
        g += "**"
    out, i = [], 0
    while i < len(g):
        c = g[i]
        if g.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif g.startswith("**", i):
            out.append(".*")
            i += 2
        elif c == "*":
            out.append("[^/]*")
            i += 1
        elif c == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(c))
            i += 1
    return re.compile("".join(out) + r"\Z")


def matches(path: str, glob: str) -> bool:
    if glob_re(glob).match(path):
        return True
    return "/" not in glob.strip().rstrip("/") and bool(glob_re(glob).match(path.rsplit("/", 1)[-1]))


def stop_paths_from_overlay(root: Path) -> tuple[list[str], str]:
    """(globs, where they came from). Raises CannotMeasure when the overlay cannot be read."""
    path = root / OVERLAY_REL
    if not path.is_file():
        return [], f"no {OVERLAY_REL}"
    try:
        from sdlc.render import load_data
        data = load_data(path.read_text(encoding="utf-8")) or {}
    except Exception as exc:
        raise CannotMeasure(f"{OVERLAY_REL} could not be read ({exc}), so its stop paths are unknown")
    if not isinstance(data, dict):
        raise CannotMeasure(f"{OVERLAY_REL} is not a mapping, so its stop paths are unknown")
    raw = data.get("stop_paths")
    if raw is None:
        return [], f"{OVERLAY_REL} sets no stop_paths"
    if isinstance(raw, str):
        raw = [raw]
    if not isinstance(raw, list):
        raise CannotMeasure(f"{OVERLAY_REL} stop_paths is not a list of globs")
    return [str(g) for g in raw if str(g).strip()], f"from {OVERLAY_REL}"


def default_branch_ref(root: Path, branch: str | None) -> tuple[str, str]:
    """(ref to read, its name). Prefers the local branch, then origin's copy."""
    if branch is None:
        from sdlc.infer import infer_default_branch
        v = infer_default_branch(root)
        if not v.is_set:
            raise CannotMeasure(f"no default branch: {v.reason}; pass --branch NAME")
        branch = v.value
    for ref in (f"refs/heads/{branch}", f"refs/remotes/origin/{branch}"):
        if _git(root, "rev-parse", "--verify", "-q", ref + "^{commit}").returncode == 0:
            return ref, ref.replace("refs/heads/", "").replace("refs/remotes/", "")
    raise CannotMeasure(f"the default branch {branch} has no commits here (checked refs/heads and origin)")


def read_commits(root: Path, ref: str, since: str | None) -> tuple[list[Commit], str]:
    """(commits newest first, a phrase saying since when)."""
    if since:
        if since.startswith("-"):
            raise CannotMeasure(f"--since {since} is not a commit in this repository")
        cp = _git(root, "rev-parse", "--verify", "-q", since + "^{commit}")
        if cp.returncode != 0:
            raise CannotMeasure(f"--since {since} is not a commit in this repository")
        base = cp.stdout.strip()
        rng, label = [f"{base}..{ref}"], f"since {since}"
    else:
        rng, label = ["--since=24 hours ago", ref], "in the last 24 hours"
    fmt = f"--format={RS}%H{US}%h{US}%an{US}%P{US}%s{US}%B{US}"
    cp = _git(root, "log", fmt, "--name-only", *rng, "--")
    if cp.returncode != 0:
        raise CannotMeasure("git log failed: " + (cp.stderr.strip() or "no reason given"))
    commits = []
    for rec in cp.stdout.split(RS):
        if not rec.strip():
            continue
        parts = rec.split(US)
        if len(parts) < 7:
            continue
        sha, short, author, parents, subject, body, files = parts[:7]
        c = Commit(sha, short, author, subject, merge=len(parents.split()) > 1)
        c.stop_classes = [m.group(1) for m in TRAILER_RE.finditer(body)]
        c.files = [f for f in files.splitlines() if f.strip()]
        commits.append(c)
    return commits, label


def digest(root: Path, since: str | None = None, stop_paths: list[str] | None = None,
           branch: str | None = None) -> dict:
    """{'state', 'reason', ...}. Never raises for a missing input: that is cannot-measure."""
    root = Path(root)
    try:
        if not root.is_dir():
            raise CannotMeasure(f"{root} is not a directory")
        top = _git(root, "rev-parse", "--show-toplevel")
        if top.returncode != 0:
            raise CannotMeasure(f"{root} is not a git repository")
        root = Path(top.stdout.strip())
        if stop_paths is None:
            globs, globs_src = stop_paths_from_overlay(root)
        else:
            globs, globs_src = stop_paths, "from --stop-paths"
        ref, ref_name = default_branch_ref(root, branch)
        commits, label = read_commits(root, ref, since)
    except CannotMeasure as exc:
        return {"state": CANNOT, "reason": str(exc)}
    for c in commits:
        for f in c.files:
            for g in globs:
                if matches(f, g):
                    c.stop_hits.append((f, g))
                    break
    flagged = [c for c in commits if c.flagged]
    state = BREACH if flagged else CLEAR
    return {"state": state, "branch": ref_name, "since": label, "commits": commits, "flagged": flagged,
            "stop_paths": globs, "stop_paths_source": globs_src,
            "reason": (f"{len(flagged)} commit(s) need you" if flagged else "nothing that landed needs you")}


def _line(c: Commit) -> str:
    return f"{c.short}  {c.subject}" + ("  (merge)" if c.merge else "")


def report(d: dict) -> str:
    if d["state"] == CANNOT:
        return f"digest: cannot-measure: {d['reason']}"
    commits, flagged = d["commits"], d["flagged"]
    authors = sorted({c.author for c in commits})
    out = [f"digest: {d['branch']} {d['since']}: {len(commits)} commit(s) by {len(authors)} author(s)"]
    sp = ", ".join(d["stop_paths"]) if d["stop_paths"] else "none"
    out.append(f"stop paths: {sp} ({d['stop_paths_source']}); Stop-Class trailers are always read")
    out.append("")
    out.append(f"Needs you ({len(flagged)})")
    if not flagged:
        out.append("  nothing: no Stop-Class trailer and no stop path touched")
    for c in flagged:
        why = [f"Stop-Class: {s}" for s in c.stop_classes]
        why += [f"touches {f} (stop path {g})" for f, g in c.stop_hits]
        out.append(f"  {_line(c)}  ({c.author})")
        out.append(f"      {'; '.join(why)}")
    rest = [c for c in commits if not c.flagged]
    by: dict[str, list[Commit]] = {}
    for c in rest:
        by.setdefault(c.author, []).append(c)
    out.append("")
    out.append(f"Landed on green ({len(rest)} commit(s), {len(by)} author(s))")
    if not rest:
        out.append("  nothing else landed")
    for author in sorted(by, key=lambda a: (-len(by[a]), a)):
        out.append(f"  {author} ({len(by[author])})")
        for c in by[author]:
            out.append(f"    {_line(c)}")
    out.append("")
    out.append("Review load saved by this digest: unmeasured.")
    out.append(f"digest: {d['state']}: {d['reason']}")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    first, _, rest = __doc__.strip().partition("\n")
    ap = argparse.ArgumentParser(prog="python3 -m sdlc digest", description=first, epilog=rest,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", nargs="?", default=".", help="the repository (default: .)")
    ap.add_argument("--since", metavar="REF", help="list commits after this one (default: the last 24 hours)")
    ap.add_argument("--stop-paths", metavar="GLOB,...",
                    help=f"comma-separated globs that need a person (default: stop_paths in {OVERLAY_REL})")
    ap.add_argument("--branch", metavar="NAME", help="the branch to read (default: the inferred default branch)")
    args = ap.parse_args(argv)
    globs = None
    if args.stop_paths is not None:
        globs = [g.strip() for g in args.stop_paths.split(",") if g.strip()]
    d = digest(Path(args.repo), since=args.since, stop_paths=globs, branch=args.branch)
    print(report(d))
    return EXIT[d["state"]]


if __name__ == "__main__":
    sys.exit(main())
