#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""What landed on the default branch, for the human who did not watch it land.

    python3 .sdlc/digest.py [REPO] [--since REF] [--stop-paths GLOB,...] [--branch NAME]
    python3 -m sdlc digest [REPO] ...   (from the kit: the same code)

Lists the commits on the default branch since REF (default: the last 24
hours), one line each (short sha, subject, author). With no REPO it reads
the current directory. It sorts them three ways:

  Needs you   a commit in a stop class with no ``Approved-by:`` trailer.
              Something got past the pre-push hook; look now.
  Approved    a commit in a stop class with an ``Approved-by:`` trailer,
              showing who approved it.
  Landed (not re-verified here)
              the rest, grouped by author, with the counts. The digest does
              not re-run any gate; it reports what the history says landed.

A commit is in a stop class when it carries a ``Stop-Class:`` trailer
(money, secrets, ...) or touches a path matching a stop path glob. The
globs come from ``.sdlc/stop-paths`` (one per line, ``#`` for comments),
plus ``stop_paths:`` in ``.sdlc/overlay.yaml``, plus ``--stop-paths``. They
match as the pre-push hook matches them (fnmatch, where ``*`` also matches
``/``, so ``billing/*`` covers ``billing/x/y.py``); a trailing ``/`` means
the whole folder, and a leading ``/`` is dropped.

``--since`` must name a commit on the branch's first-parent chain: a commit
that reached the branch through a merge has no single place in its history,
so the digest says so and names the merge to use instead.

Read-only. Standard library and local, read-only git only. This file is
self-contained, so the installer copies it into a repository as
``.sdlc/digest.py`` and it runs with no kit and no pip.

States and exit codes:
  0  clear           nothing landed that needs you
  1  breach          at least one commit is in "Needs you"
  2  cannot-measure  no git, not a repository, no default branch, a bad
                     REF, or a stop-paths source that cannot be read

Review load saved by this digest: unmeasured. The digest shows what a
person would otherwise have to find; it does not measure that load.
"""
from __future__ import annotations

import argparse
import fnmatch
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

CLEAR, BREACH, CANNOT = "clear", "breach", "cannot-measure"
EXIT = {CLEAR: 0, BREACH: 1, CANNOT: 2}
STOP_PATHS_REL = ".sdlc/stop-paths"
OVERLAY_REL = ".sdlc/overlay.yaml"
RS, US = "\x1e", "\x1f"
TRAILER_LINE_RE = re.compile(r"^([A-Za-z0-9-]+):[ \t]*(.*?)\s*$", re.M)


@dataclass
class Commit:
    sha: str
    short: str
    author: str
    subject: str
    stop_classes: list = field(default_factory=list)
    approved_by: list = field(default_factory=list)
    stop_hits: list = field(default_factory=list)  # (path, glob)
    merge: bool = False
    files: list = field(default_factory=list)

    @property
    def flagged(self) -> bool:
        return bool(self.stop_classes or self.stop_hits)

    @property
    def needs_you(self) -> bool:
        return self.flagged and not self.approved_by


class CannotMeasure(Exception):
    pass


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=120, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise CannotMeasure(f"git could not run ({exc})")


# ---------------------------------------------------------------- stop paths

def normalize(glob: str) -> str:
    """A glob as the hook reads it: trimmed, one leading / dropped, a trailing / the whole folder."""
    g = glob.strip()
    if g.startswith("/"):
        g = g[1:]
    if g.endswith("/"):
        g += "*"
    return g


def matches(path: str, glob: str) -> bool:
    """fnmatch, case-sensitive, where * also matches / (as in a sh case pattern)."""
    g = normalize(glob)
    return bool(g) and fnmatch.fnmatchcase(path, g)


def read_stop_paths(root: Path) -> list[str] | None:
    """The globs in .sdlc/stop-paths, or None when the file is absent."""
    path = root / STOP_PATHS_REL
    if not path.is_file():
        return None
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise CannotMeasure(f"{STOP_PATHS_REL} could not be read ({exc}), so its stop paths are unknown")
    out = []
    for line in text.splitlines():
        g = line.strip()
        if g and not g.startswith("#"):
            out.append(g)
    return out


def _scalar(raw: str) -> str:
    """One YAML scalar, unquoted, with any trailing comment removed."""
    v = raw.strip()
    if v[:1] in ("'", '"'):
        end = v.find(v[0], 1)
        if end == -1:
            raise CannotMeasure(f"{OVERLAY_REL} stop_paths holds an unclosed quote: {raw.strip()}")
        return v[1:end]
    return re.split(r"\s+#", v, maxsplit=1)[0].strip()


def _flow_items(inner: str) -> list[str]:
    items, cur, quote = [], "", ""
    for ch in inner:
        if quote:
            cur += ch
            if ch == quote:
                quote = ""
        elif ch in ("'", '"'):
            quote = ch
            cur += ch
        elif ch == ",":
            items.append(cur)
            cur = ""
        else:
            cur += ch
    items.append(cur)
    return [_scalar(i) for i in items if i.strip()]


def overlay_stop_paths(text: str) -> list[str] | None:
    """The top-level `stop_paths:` of an overlay, read with no YAML library.

    None when the key is absent. Raises CannotMeasure when the value is not
    a list of globs (or one glob).
    """
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"^stop_paths\s*:(.*)$", line)
        if not m:
            continue
        rest = m.group(1).strip()
        if rest.startswith("#"):
            rest = ""
        if rest == "":
            out = []
            for nxt in lines[i + 1:]:
                if not nxt.strip() or nxt.lstrip().startswith("#"):
                    continue
                item = re.match(r"^\s*-\s+(.*)$", nxt) or re.match(r"^\s*-()$", nxt)
                if item:
                    v = _scalar(item.group(1))
                    if v:
                        out.append(v)
                    continue
                if nxt[0].isspace():
                    raise CannotMeasure(f"{OVERLAY_REL} stop_paths holds a line that is not a list item: "
                                        f"{nxt.strip()}")
                break
            return out
        if rest.startswith("["):
            close = rest.rfind("]")
            if close == -1:
                raise CannotMeasure(f"{OVERLAY_REL} stop_paths opens a [ list it never closes")
            return _flow_items(rest[1:close])
        if rest in ("~", "null", "Null", "NULL"):
            return []
        if rest[:1] not in ("'", '"') and re.fullmatch(
                r"[-+]?\d[\d_.]*([eE][-+]?\d+)?|true|false|yes|no|on|off", rest.split(" #")[0].strip(), re.I):
            raise CannotMeasure(f"{OVERLAY_REL} stop_paths is not a list of globs: {rest}")
        v = _scalar(rest)
        return [v] if v else []
    return None


def stop_paths(root: Path, extra: list[str] | None) -> tuple[list[str], list[str]]:
    """(globs, sources read). Raises CannotMeasure when a source exists but cannot be read."""
    globs, sources = [], []
    from_file = read_stop_paths(root)
    if from_file is not None:
        globs += from_file
        sources.append(STOP_PATHS_REL)
    overlay = root / OVERLAY_REL
    if overlay.is_file():
        try:
            text = overlay.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise CannotMeasure(f"{OVERLAY_REL} could not be read ({exc}), so its stop paths are unknown")
        from_overlay = overlay_stop_paths(text)
        if from_overlay is not None:
            globs += from_overlay
            sources.append(OVERLAY_REL)
    if extra:
        globs += extra
        sources.append("--stop-paths")
    seen, out = set(), []
    for g in globs:
        if normalize(g) and g not in seen:
            seen.add(g)
            out.append(g)
    return out, sources


# ---------------------------------------------------------------- the branch

def infer_default_branch(root: Path) -> tuple[str | None, str]:
    """(branch, '') or (None, why). origin/HEAD, then the one conventional local branch."""
    cp = _git(root, "symbolic-ref", "--quiet", "refs/remotes/origin/HEAD")
    if cp.returncode == 0 and cp.stdout.strip():
        return cp.stdout.strip().rsplit("refs/remotes/origin/", 1)[-1], ""
    cp = _git(root, "for-each-ref", "--format=%(refname:short)", "refs/heads")
    local = [b for b in cp.stdout.splitlines() if b] if cp.returncode == 0 else []
    conventional = [b for b in ("main", "master", "trunk") if b in local]
    if len(conventional) == 1:
        return conventional[0], ""
    if len(local) == 1:
        return local[0], ""
    return None, f"no origin/HEAD and {len(local)} local branches with no single conventional default"


def default_branch_ref(root: Path, branch: str | None) -> tuple[str, str]:
    """(ref to read, its name). Prefers the local branch, then origin's copy."""
    if branch is None:
        branch, why = infer_default_branch(root)
        if branch is None:
            raise CannotMeasure(f"no default branch: {why}; pass --branch NAME")
    for ref in (f"refs/heads/{branch}", f"refs/remotes/origin/{branch}"):
        if _git(root, "rev-parse", "--verify", "-q", ref + "^{commit}").returncode == 0:
            return ref, ref.replace("refs/heads/", "").replace("refs/remotes/", "")
    raise CannotMeasure(f"the default branch {branch} has no commits here (checked refs/heads and origin)")


def since_base(root: Path, ref: str, name: str, since: str) -> str:
    """The full sha of --since, once it is known to be on the first-parent chain of ref."""
    if since.startswith("-"):
        raise CannotMeasure(f"--since {since} is not a commit in this repository")
    cp = _git(root, "rev-parse", "--verify", "-q", since + "^{commit}")
    if cp.returncode != 0:
        raise CannotMeasure(f"--since {since} is not a commit in this repository")
    base = cp.stdout.strip()
    if _git(root, "merge-base", "--is-ancestor", base, ref).returncode != 0:
        raise CannotMeasure(f"--since {since} is a commit, but not in the history of {name}, so there is "
                            f"nothing to count from. Pass a commit on {name}.")
    fp = _git(root, "rev-list", "--first-parent", ref).stdout.split()
    if base in fp:
        return base
    after = set(_git(root, "rev-list", "--ancestry-path", f"{base}..{ref}").stdout.split())
    merges = [c for c in fp if c in after]
    hint = ""
    if merges:
        short = _git(root, "rev-parse", "--short", merges[-1]).stdout.strip()
        hint = (f" It reached {name} through the merge {short}; --since {short} lists what landed "
                f"after that merge.")
    raise CannotMeasure(f"--since {since} is a commit, but not on the first-parent chain of {name}: it "
                        f"came in through a merge, so it has no single place in {name}'s history.{hint} "
                        f"Pass a first-parent commit; `git log --first-parent --oneline {name}` lists them.")


# ---------------------------------------------------------------- commits

def _trailers(block: str, body: str) -> tuple[list[str], list[str]]:
    """(Stop-Class values, Approved-by values). git's own trailer parser when it
    has one; an old git prints the placeholder back, so read the message."""
    text = body if block.startswith("%(trailers") else block
    stop, approved = [], []
    for key, value in TRAILER_LINE_RE.findall(text):
        if not value:
            continue
        if key.lower() == "stop-class":
            stop.append(value)
        elif key.lower() == "approved-by":
            approved.append(value)
    return stop, approved


def read_commits(root: Path, ref: str, base: str | None) -> list[Commit]:
    """Commits newest first: base..ref, or the last 24 hours when base is None."""
    rng = [f"{base}..{ref}"] if base else ["--since=24 hours ago", ref]
    fmt = f"--format={RS}%H{US}%h{US}%an{US}%P{US}%s{US}%(trailers:only,unfold){US}%B{US}"
    cp = _git(root, "-c", "core.quotepath=off", "log", fmt, "--name-only", "--cc", *rng, "--")
    if cp.returncode != 0:
        raise CannotMeasure("git log failed: " + (cp.stderr.strip() or "no reason given"))
    commits = []
    for rec in cp.stdout.split(RS):
        if not rec.strip():
            continue
        parts = rec.split(US)
        if len(parts) < 8:
            continue
        sha, short, author, parents, subject, block, body, files = parts[:8]
        c = Commit(sha, short, author, subject, merge=len(parents.split()) > 1)
        c.stop_classes, c.approved_by = _trailers(block, body)
        c.files = [f for f in files.splitlines() if f.strip()]
        commits.append(c)
    return commits


def digest(root: Path, since: str | None = None, extra_stop_paths: list[str] | None = None,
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
        globs, sources = stop_paths(root, extra_stop_paths)
        ref, ref_name = default_branch_ref(root, branch)
        base = since_base(root, ref, ref_name, since) if since else None
        commits = read_commits(root, ref, base)
    except CannotMeasure as exc:
        return {"state": CANNOT, "reason": str(exc)}
    for c in commits:
        for f in c.files:
            g = next((g for g in globs if matches(f, g)), None)
            if g is not None:
                c.stop_hits.append((f, g))
    needs = [c for c in commits if c.needs_you]
    approved = [c for c in commits if c.flagged and not c.needs_you]
    state = BREACH if needs else CLEAR
    return {"state": state, "branch": ref_name, "since": f"since {since}" if since else "in the last 24 hours",
            "commits": commits, "needs": needs, "approved": approved, "flagged": needs + approved,
            "stop_paths": globs, "stop_paths_sources": sources,
            "reason": (f"{len(needs)} commit(s) need you" if needs else "nothing that landed needs you")}


# ---------------------------------------------------------------- report

def _line(c: Commit) -> str:
    return f"{c.short}  {c.subject}" + ("  (merge)" if c.merge else "")


def _why(c: Commit) -> str:
    why = [f"Stop-Class: {s}" for s in c.stop_classes]
    why += [f"touches {f} (stop path {g})" for f, g in c.stop_hits[:3]]
    if len(c.stop_hits) > 3:
        why.append(f"and {len(c.stop_hits) - 3} more stop-path file(s)")
    return "; ".join(why)


def report(d: dict) -> str:
    if d["state"] == CANNOT:
        return f"digest: cannot-measure: {d['reason']}"
    commits, needs, approved = d["commits"], d["needs"], d["approved"]
    authors = sorted({c.author for c in commits})
    out = [f"digest: {d['branch']} {d['since']}: {len(commits)} commit(s) by {len(authors)} author(s)"]
    sp = ", ".join(d["stop_paths"]) if d["stop_paths"] else "none"
    src = ", ".join(d["stop_paths_sources"]) or f"no {STOP_PATHS_REL}"
    out.append(f"stop paths: {sp} (from {src}); Stop-Class trailers are always read")
    out.append("")
    out.append(f"Needs you ({len(needs)})")
    if not needs:
        out.append("  nothing: every commit in a stop class carries an Approved-by: trailer")
    for c in needs:
        out.append(f"  {_line(c)}  ({c.author})")
        out.append(f"      {_why(c)}; no Approved-by: trailer")
    if needs:
        out.append("  (A push approved with SDLC_APPROVED leaves no trailer in history, so its commits "
                   "are listed here too.)")
    out.append("")
    out.append(f"Approved ({len(approved)})")
    if not approved:
        out.append("  nothing in a stop class was approved in this window")
    for c in approved:
        out.append(f"  {_line(c)}  ({c.author})")
        out.append(f"      {_why(c)}; approved by {', '.join(c.approved_by)}")
    rest = [c for c in commits if not c.flagged]
    by: dict[str, list[Commit]] = {}
    for c in rest:
        by.setdefault(c.author, []).append(c)
    out.append("")
    out.append(f"Landed (not re-verified here): {len(rest)} commit(s) by {len(by)} author(s)")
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


def _prog() -> str:
    here = Path(__file__).resolve()
    return "python3 .sdlc/digest.py" if here.parent.name == ".sdlc" else "python3 -m sdlc digest"


def main(argv: list[str] | None = None) -> int:
    first, _, rest = __doc__.strip().partition("\n")
    ap = argparse.ArgumentParser(prog=_prog(), description=first, epilog=rest,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", nargs="?", default=".", help="the repository (default: the current directory)")
    ap.add_argument("--since", metavar="REF",
                    help="list commits after this first-parent commit (default: the last 24 hours)")
    ap.add_argument("--stop-paths", metavar="GLOB,...",
                    help=f"comma-separated globs added to those in {STOP_PATHS_REL} and {OVERLAY_REL}")
    ap.add_argument("--branch", metavar="NAME", help="the branch to read (default: the inferred default branch)")
    args = ap.parse_args(argv)
    extra = None
    if args.stop_paths is not None:
        extra = [g.strip() for g in args.stop_paths.split(",") if g.strip()]
    d = digest(Path(args.repo), since=args.since, extra_stop_paths=extra, branch=args.branch)
    print(report(d))
    return EXIT[d["state"]]


if __name__ == "__main__":
    sys.exit(main())
