#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""What landed on the default branch, and what waits to land, for the human.

    python3 .sdlc/digest.py [REPO] [--since REF] [--stop-paths GLOB,...]
                            [--branch NAME] [--no-branches] [--prs]
    python3 -m sdlc digest [REPO] ...   (from the kit: the same code)

Lists the commits on the default branch since REF (default: the last 24
hours), one line each (short sha, subject, author). With no REPO it reads
the current directory. It sorts them four ways:

  Needs you   a commit in a stop class with no valid approval: no
              ``Approved-by:`` trailer, or only one naming the commit's own
              author ("approved by its own author"). Something got past
              the pre-push hook; look now.
  Approved    a commit in a stop class with an ``Approved-by:`` trailer
              naming someone other than its author, and who that is.
  Waiting to land
              each remote branch (refs/remotes/*/*, not HEAD and not the
              default branch) with commits the default branch does not
              have: its name, commits ahead, last author and the age of its
              last commit, flagged "needs you" when any of those commits is
              in a stop class with no valid approval. Each approved
              stop-class commit shows "approved by <name>", so a forged
              name is visible before it lands. Flagged branches come
              first, then the oldest. ``--no-branches`` skips this; with no
              remotes it is skipped quietly. This is the queue: the view of
              the pull-request flood.
  Open pull requests
              only with ``--prs``: each open pull request that ``gh pr list``
              names (number, title, author), flagged "needs you" when a
              commit on its head branch, as fetched here
              (``<remote>/<head>`` not in ``<remote>/<base>``), is in a stop
              class with no valid approval. A head not fetched says so.
              With no ``gh`` on PATH it reads "not read (no gh)"; with no
              GitHub remote, or when gh fails, it says that. It never
              changes the state: the queue above already counts the same
              branches, and the pull-request gate (``.sdlc/pr_gate.py``,
              ``install.sh --ci``) judges each one on the server.
  Landed (not re-verified here)
              the rest, grouped by author, with the counts. The digest does
              not re-run any gate; it reports what the history says landed.

A commit is in a stop class when it carries a ``Stop-Class:`` trailer
(money, secrets, ...), touches a path matching a stop path glob, or changes
one of the gate's own files (a "gate change", always): ``.sdlc/stop-paths``,
``.sdlc/digest.py``, ``.sdlc/pr_gate.py`` or
``.github/workflows/sdlc-gate.yml``. The
globs come from ``.sdlc/stop-paths`` in the working copy, plus the same file
on the default branch of each remote (``refs/remotes/<remote>/<default>``),
plus ``stop_paths:`` in ``.sdlc/overlay.yaml``, plus ``--stop-paths``: a
branch never rewrites the gate that judges it. They match as the pre-push
hook matches them (fnmatch, where ``*`` also matches ``/``, so ``billing/*``
covers ``billing/x/y.py``), in any case (``billing/*`` covers
``Billing/x.py``: on a case-insensitive file system that is the same
folder); a trailing ``/`` means the whole folder, and a leading ``/`` is
dropped. An approval matches the author when it equals the
author's name or email (trimmed, any case), or holds ``<email>`` or a name
before ``<`` that does.

``--since`` must name a commit on the branch's first-parent chain: a commit
that reached the branch through a merge has no single place in its history,
so the digest says so and names the merge to use instead.

Read-only. Standard library and local, read-only git only; ``--prs`` adds
one read-only ``gh pr list`` call. This file is self-contained, so the installer copies it into a repository as
``.sdlc/digest.py`` and it runs with no kit and no pip.

States and exit codes:
  0  clear           nothing landed or waiting needs you
  1  breach          a commit is in "Needs you", or a branch waiting to land
                     is flagged "needs you"
  2  cannot-measure  no git, not a repository, no default branch, a bad
                     REF, or a stop-paths source that cannot be read

After the sections it prints the routed share, which it does measure:

  Branches waiting for you: K2 of M branch(es).
  Routed to you: K of N commit(s) landed (P%).

K is the commits under "Needs you", N every commit that landed in the
window, P the whole-number percentage ("n/a" when N is 0); K2 is the
branches waiting to land that are flagged "needs you", of M waiting. Review
load saved: unmeasured. The routed share is measured; compare it with how
many commits a person read before the digest.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

CLEAR, BREACH, CANNOT = "clear", "breach", "cannot-measure"
EXIT = {CLEAR: 0, BREACH: 1, CANNOT: 2}
STOP_PATHS_REL = ".sdlc/stop-paths"
DIGEST_REL = ".sdlc/digest.py"
PR_GATE_REL = ".sdlc/pr_gate.py"
WORKFLOW_REL = ".github/workflows/sdlc-gate.yml"
# The gate's own files: a change to any of them is a stop class, always.
GATE_FILES = (STOP_PATHS_REL, DIGEST_REL, PR_GATE_REL, WORKFLOW_REL)
OVERLAY_REL = ".sdlc/overlay.yaml"
RS, US = "\x1e", "\x1f"
TRAILER_LINE_RE = re.compile(r"^([A-Za-z0-9-]+):[ \t]*(.*?)\s*$", re.M)


@dataclass
class Commit:
    sha: str
    short: str
    author: str
    subject: str
    email: str = ""
    when: int = 0  # committer time, seconds since the epoch
    stop_classes: list = field(default_factory=list)
    approved_by: list = field(default_factory=list)
    stop_hits: list = field(default_factory=list)  # (path, glob)
    gate_changes: list = field(default_factory=list)  # gate files it changes
    merge: bool = False
    files: list = field(default_factory=list)

    @property
    def flagged(self) -> bool:
        return bool(self.stop_classes or self.stop_hits or self.gate_changes)

    @property
    def valid_approvals(self) -> list:
        """Approved-by: values that name someone other than the author."""
        return [a for a in self.approved_by if not is_author(a, self.author, self.email)]

    @property
    def self_approvals(self) -> list:
        """Approved-by: values that name the commit's own author: not an approval."""
        return [a for a in self.approved_by if is_author(a, self.author, self.email)]

    @property
    def needs_you(self) -> bool:
        return self.flagged and not self.valid_approvals


def _norm(value: str) -> str:
    return value.strip().lower()


def is_author(value: str, name: str, email: str) -> bool:
    """True when an approval names the commit's author, as the hook reads it:
    the value equals the author's name or email (trimmed, any case), or it
    holds "<email>" naming the author's email, or a name before "<" that is
    the author's name."""
    v, an, ae = _norm(value), _norm(name), _norm(email)
    if not v:
        return False
    if v == an or (ae and v == ae):
        return True
    m = re.match(r".*<([^>]*)>", v, re.S)
    if m:
        if ae and _norm(m.group(1)) == ae:
            return True
        before = _norm(v[:v.find("<")])
        if before and before == an:
            return True
    return False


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
    """fnmatch in any case, where * also matches / (as in a sh case pattern).

    Both sides are lowercased first, as the hook does with tr: on a
    case-insensitive file system Billing/ and billing/ are one folder."""
    g = normalize(glob)
    return bool(g) and fnmatch.fnmatchcase(path.lower(), g.lower())


def gate_file(path: str) -> bool:
    """True when path is one of the gate's own files (in any case)."""
    return path.lower() in GATE_FILES


def parse_stop_paths(text: str) -> list[str]:
    """The globs in a stop-paths file: blank lines and # comments dropped."""
    out = []
    for line in text.splitlines():
        g = line.strip()
        if g and not g.startswith("#"):
            out.append(g)
    return out


def read_stop_paths(root: Path) -> list[str] | None:
    """The globs in the working copy's .sdlc/stop-paths, or None when the file is absent."""
    path = root / STOP_PATHS_REL
    if not path.is_file():
        return None
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise CannotMeasure(f"{STOP_PATHS_REL} could not be read ({exc}), so its stop paths are unknown")
    return parse_stop_paths(text)


def remotes(root: Path) -> list[str]:
    cp = _git(root, "remote")
    return [r for r in cp.stdout.split() if r] if cp.returncode == 0 else []


def remote_stop_paths(root: Path, branch: str | None) -> list[tuple[str, list[str]]]:
    """(source, globs) for .sdlc/stop-paths on each remote's copy of the default branch."""
    out = []
    if not branch:
        return out
    for r in remotes(root):
        ref = f"refs/remotes/{r}/{branch}"
        if _git(root, "rev-parse", "--verify", "-q", ref + "^{commit}").returncode != 0:
            continue
        cp = _git(root, "show", f"{ref}:{STOP_PATHS_REL}")
        if cp.returncode == 0:
            out.append((f"{r}/{branch}:{STOP_PATHS_REL}", parse_stop_paths(cp.stdout)))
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


def stop_paths(root: Path, extra: list[str] | None,
               branch: str | None = None) -> tuple[list[str], list[str]]:
    """(globs, sources read). The union of the working copy's .sdlc/stop-paths,
    the same file on each remote's default branch, the overlay and extra.
    Raises CannotMeasure when a local source exists but cannot be read."""
    globs, sources = [], []
    from_file = read_stop_paths(root)
    if from_file is not None:
        globs += from_file
        sources.append(STOP_PATHS_REL)
    for source, from_remote in remote_stop_paths(root, branch):
        globs += from_remote
        sources.append(source)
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


def default_branch_ref(root: Path, branch: str | None) -> tuple[str, str, str]:
    """(ref to read, its name, the branch name). Prefers the local branch, then origin's copy."""
    if branch is None:
        branch, why = infer_default_branch(root)
        if branch is None:
            raise CannotMeasure(f"no default branch: {why}; pass --branch NAME")
    for ref in (f"refs/heads/{branch}", f"refs/remotes/origin/{branch}"):
        if _git(root, "rev-parse", "--verify", "-q", ref + "^{commit}").returncode == 0:
            return ref, ref.replace("refs/heads/", "").replace("refs/remotes/", ""), branch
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


def read_commits(root: Path, revs: list[str]) -> list[Commit]:
    """Commits newest first, for the git log revision arguments revs."""
    fmt = f"--format={RS}%H{US}%h{US}%an{US}%ae{US}%ct{US}%P{US}%s{US}%(trailers:only,unfold){US}%B{US}"
    cp = _git(root, "-c", "core.quotepath=off", "log", fmt, "--name-only", "--cc", *revs, "--")
    if cp.returncode != 0:
        raise CannotMeasure("git log failed: " + (cp.stderr.strip() or "no reason given"))
    commits = []
    for rec in cp.stdout.split(RS):
        if not rec.strip():
            continue
        parts = rec.split(US)
        if len(parts) < 10:
            continue
        sha, short, author, email, when, parents, subject, block, body, files = parts[:10]
        c = Commit(sha, short, author, subject, email=email, merge=len(parents.split()) > 1,
                   when=int(when) if when.strip().isdigit() else 0)
        c.stop_classes, c.approved_by = _trailers(block, body)
        c.files = [f for f in files.splitlines() if f.strip()]
        commits.append(c)
    return commits


def classify(commits: list[Commit], globs: list[str]) -> None:
    """Mark each commit's stop-path hits and gate changes."""
    for c in commits:
        c.gate_changes = [f for f in c.files if gate_file(f)]
        for f in c.files:
            g = next((g for g in globs if matches(f, g)), None)
            if g is not None:
                c.stop_hits.append((f, g))


def _remote_of(short: str, names: list[str]) -> str | None:
    """The remote a refs/remotes/ short name belongs to (the longest that fits: names may hold /)."""
    fits = [r for r in names if short.startswith(r + "/")]
    return max(fits, key=len) if fits else None


def waiting_branches(root: Path, ref: str, branch: str, globs: list[str],
                     now: float | None = None) -> list[dict] | None:
    """Remote branches with commits ref does not have, flagged first, then oldest.

    None when the repository has no remotes (the section is skipped quietly).
    """
    names = remotes(root)
    if not names:
        return None
    cp = _git(root, "for-each-ref", "--format=%(refname)%09%(symref)", "refs/remotes")
    if cp.returncode != 0:
        raise CannotMeasure("git for-each-ref failed: " + (cp.stderr.strip() or "no reason given"))
    now = time.time() if now is None else now
    out = []
    for line in cp.stdout.splitlines():
        refname, _, symref = line.partition("\t")
        if not refname.startswith("refs/remotes/") or symref:
            continue
        short = refname[len("refs/remotes/"):]
        remote = _remote_of(short, names)
        if remote is None:
            continue
        name = short[len(remote) + 1:]
        if name in ("HEAD", branch):
            continue
        commits = read_commits(root, [refname, "--not", ref])
        if not commits:
            continue
        classify(commits, globs)
        tip = _git(root, "rev-parse", "--verify", "-q", refname + "^{commit}").stdout.strip()
        last = next((c for c in commits if c.sha == tip), commits[0])
        needs = [c for c in commits if c.needs_you]
        approved = [c for c in commits if c.flagged and not c.needs_you]
        out.append({"name": short, "ahead": len(commits), "author": last.author,
                    "age": max(0, int(now - last.when)) if last.when else None,
                    "needs": needs, "approved": approved, "commits": commits})
    out.sort(key=lambda b: (not b["needs"], -(b["age"] or 0), b["name"]))
    return out


# ---------------------------------------------------------------- open pull requests

def github_remote(root: Path) -> str | None:
    """The remote whose URL is on a GitHub host (origin first), or None."""
    names = remotes(root)
    for r in sorted(names, key=lambda n: n != "origin"):
        cp = _git(root, "remote", "get-url", r)
        if cp.returncode == 0 and "github" in cp.stdout.lower():
            return r
    return None


def _ref_ok(root: Path, ref: str) -> bool:
    return _git(root, "rev-parse", "--verify", "-q", ref + "^{commit}").returncode == 0


def open_prs(root: Path, globs: list[str], branch: str) -> dict:
    """{'read': bool, 'why': str, 'prs': [...]}. Never raises: this section is optional."""
    gh = shutil.which("gh")
    if not gh:
        return {"read": False, "why": "no gh", "prs": []}
    remote = github_remote(root)
    if remote is None:
        return {"read": False, "why": "no GitHub remote", "prs": []}
    try:
        cp = subprocess.run([gh, "pr", "list", "--state", "open", "--limit", "100", "--json",
                             "number,title,author,headRefName,baseRefName"], cwd=str(root),
                            capture_output=True, text=True, encoding="utf-8", errors="replace",
                            timeout=60, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        return {"read": False, "why": f"gh could not run ({exc})", "prs": []}
    if cp.returncode != 0:
        first = (cp.stderr.strip().splitlines() or ["no reason given"])[0]
        return {"read": False, "why": f"gh failed: {first}", "prs": []}
    try:
        rows = json.loads(cp.stdout or "[]")
        if not isinstance(rows, list):
            raise ValueError("not a list")
    except ValueError:
        return {"read": False, "why": "gh did not return a JSON list", "prs": []}
    prs = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        author = row.get("author") or {}
        pr = {"number": row.get("number"), "title": str(row.get("title") or ""),
              "author": str(author.get("login") or author.get("name") or "unknown")
              if isinstance(author, dict) else str(author),
              "head": str(row.get("headRefName") or ""), "base": str(row.get("baseRefName") or branch),
              "fetched": False, "needs": [], "ahead": 0, "note": ""}
        head_ref = f"refs/remotes/{remote}/{pr['head']}"
        base_ref = next((r for r in (f"refs/remotes/{remote}/{pr['base']}", f"refs/heads/{pr['base']}")
                         if _ref_ok(root, r)), None)
        if not pr["head"] or not _ref_ok(root, head_ref):
            pr["note"] = f"head {remote}/{pr['head']} not fetched here (git fetch {remote}, or a fork)"
        elif base_ref is None:
            pr["note"] = f"base {pr['base']} not fetched here (git fetch {remote})"
        else:
            try:
                commits = read_commits(root, [head_ref, "--not", base_ref])
            except CannotMeasure as exc:
                pr["note"] = f"its commits could not be read ({exc})"
            else:
                classify(commits, globs)
                pr.update(fetched=True, ahead=len(commits), needs=[c for c in commits if c.needs_you])
        prs.append(pr)
    prs.sort(key=lambda p: (not p["needs"], p["number"] if isinstance(p["number"], int) else 0))
    return {"read": True, "why": f"from gh pr list; commits read from {remote}", "prs": prs}


def digest(root: Path, since: str | None = None, extra_stop_paths: list[str] | None = None,
           branch: str | None = None, branches: bool = True, prs: bool = False) -> dict:
    """{'state', 'reason', ...}. Never raises for a missing input: that is cannot-measure."""
    root = Path(root)
    try:
        if not root.is_dir():
            raise CannotMeasure(f"{root} is not a directory")
        top = _git(root, "rev-parse", "--show-toplevel")
        if top.returncode != 0:
            raise CannotMeasure(f"{root} is not a git repository")
        root = Path(top.stdout.strip())
        ref, ref_name, branch_name = default_branch_ref(root, branch)
        globs, sources = stop_paths(root, extra_stop_paths, branch_name)
        base = since_base(root, ref, ref_name, since) if since else None
        revs = [f"{base}..{ref}"] if base else ["--since=24 hours ago", ref]
        commits = read_commits(root, revs)
        waiting = waiting_branches(root, ref, branch_name, globs) if branches else None
    except CannotMeasure as exc:
        return {"state": CANNOT, "reason": str(exc)}
    pulls = open_prs(root, globs, branch_name) if prs else None
    classify(commits, globs)
    needs = [c for c in commits if c.needs_you]
    approved = [c for c in commits if c.flagged and not c.needs_you]
    flagged_branches = [b for b in (waiting or []) if b["needs"]]
    reasons = []
    if needs:
        reasons.append(f"{len(needs)} commit(s) need you")
    if flagged_branches:
        reasons.append(f"{len(flagged_branches)} branch(es) waiting to land need you")
    state = BREACH if reasons else CLEAR
    return {"state": state, "branch": ref_name, "since": f"since {since}" if since else "in the last 24 hours",
            "commits": commits, "needs": needs, "approved": approved, "flagged": needs + approved,
            "waiting": waiting, "prs": pulls, "brake": (root / "BRAKE").exists(), "stop_paths": globs, "stop_paths_sources": sources,
            "reason": "; ".join(reasons) if reasons else "nothing that landed or waits needs you"}


# ---------------------------------------------------------------- report

def percent(k: int, n: int) -> str:
    """k of n as a whole-number percentage ("33%"), or "n/a" when n is 0."""
    if n <= 0:
        return "n/a"
    return f"{(200 * k + n) // (2 * n)}%"  # rounds half up, in integers


def routed_line(d: dict) -> str:
    """The share of what landed, and of what waits, that the digest routes to a person."""
    k, n = len(d["needs"]), len(d["commits"])
    landed = f"Routed to you: {k} of {n} commit(s) landed ({percent(k, n)})."
    waiting = d.get("waiting")
    if waiting is None:
        return "Branches waiting for you: not read (--no-branches, or no remote).\n" + landed
    k2 = sum(1 for b in waiting if b["needs"])
    return f"Branches waiting for you: {k2} of {len(waiting)} branch(es).\n" + landed


def _line(c: Commit) -> str:
    return f"{c.short}  {c.subject}" + ("  (merge)" if c.merge else "")


def _why(c: Commit) -> str:
    why = [f"Stop-Class: {s}" for s in c.stop_classes]
    if c.gate_changes:
        why.append(f"gate change (changes {', '.join(c.gate_changes)})")
    why += [f"touches {f} (stop path {g})" for f, g in c.stop_hits[:3]]
    if len(c.stop_hits) > 3:
        why.append(f"and {len(c.stop_hits) - 3} more stop-path file(s)")
    return "; ".join(why)


def _unapproved(c: Commit) -> str:
    """Why a flagged commit has no valid approval."""
    if c.self_approvals:
        return f"approved by its own author ({', '.join(c.self_approvals)}), which does not count"
    return "no Approved-by: trailer"


def _age(seconds: int | None) -> str:
    if seconds is None:
        return "age unknown"
    if seconds < 3600:
        return f"{max(1, seconds // 60)} min ago"
    if seconds < 48 * 3600:
        return f"{seconds // 3600} h ago"
    return f"{seconds // 86400} days ago"


def _waiting(d: dict) -> list[str]:
    waiting = d.get("waiting")
    if waiting is None:
        return []
    flagged = sum(1 for b in waiting if b["needs"])
    out = ["", f"Waiting to land ({len(waiting)} branch(es) not merged into {d['branch']}; "
               f"{flagged} need you; flagged first, then oldest)"]
    if not waiting:
        out.append(f"  nothing: every remote branch is merged into {d['branch']}")
    for b in waiting:
        mark = "needs you  " if b["needs"] else "           "
        out.append(f"  {mark}{b['name']}  {b['ahead']} ahead, last by {b['author']}, {_age(b['age'])}")
        for c in b["needs"][:3]:
            out.append(f"                 {c.short}  {c.subject}: {_why(c)}; {_unapproved(c)}")
        if len(b["needs"]) > 3:
            out.append(f"                 and {len(b['needs']) - 3} more commit(s) that need you")
        # The approver's name, in the queue, before it lands: a forged one is visible here.
        for c in b.get("approved", [])[:3]:
            out.append(f"                 {c.short}  {c.subject}: {_why(c)}; "
                       f"approved by {', '.join(c.valid_approvals)} (author {c.author})")
        if len(b.get("approved", [])) > 3:
            out.append(f"                 and {len(b['approved']) - 3} more approved commit(s)")
    return out


def _prs(d: dict) -> list[str]:
    pulls = d.get("prs")
    if pulls is None:
        return []
    if not pulls["read"]:
        return ["", f"Open pull requests: not read ({pulls['why']})"]
    items = pulls["prs"]
    flagged = sum(1 for p in items if p["needs"])
    out = ["", f"Open pull requests ({len(items)} open; {flagged} need you; {pulls['why']}; "
               "the server's gate judges reviews, this reads trailers)"]
    if not items:
        out.append("  nothing open")
    for p in items:
        mark = "needs you  " if p["needs"] else "           "
        head = f"#{p['number']}  {p['title']}  (by {p['author']}, {p['head']} -> {p['base']})"
        out.append(f"  {mark}{head}" + (f": {p['note']}" if p["note"] else f", {p['ahead']} commit(s)"))
        for c in p["needs"][:3]:
            out.append(f"                 {c.short}  {c.subject}: {_why(c)}; {_unapproved(c)}")
        if len(p["needs"]) > 3:
            out.append(f"                 and {len(p['needs']) - 3} more commit(s) that need you")
    return out


def report(d: dict) -> str:
    if d["state"] == CANNOT:
        return f"digest: cannot-measure: {d['reason']}"
    commits, needs, approved = d["commits"], d["needs"], d["approved"]
    authors = sorted({c.author for c in commits})
    out = ["BRAKE is on: a BRAKE file is at the repository root, so the pre-push hook refuses every push. "
           "Remove the file to lift it."] if d.get("brake") else []
    out.append(f"digest: {d['branch']} {d['since']}: {len(commits)} commit(s) by {len(authors)} author(s)")
    sp = ", ".join(d["stop_paths"]) if d["stop_paths"] else "none"
    src = ", ".join(d["stop_paths_sources"]) or f"no {STOP_PATHS_REL}"
    out.append(f"stop paths: {sp} (from {src}); Stop-Class trailers and gate changes "
               f"({', '.join(GATE_FILES)}) are always read")
    out.append("")
    out.append(f"Needs you ({len(needs)})")
    if not needs:
        out.append("  nothing: every commit in a stop class carries an approval by someone other than its author")
    for c in needs:
        out.append(f"  {_line(c)}  ({c.author})")
        out.append(f"      {_why(c)}; {_unapproved(c)}")
    if needs:
        out.append("  (A push approved with SDLC_APPROVED leaves no trailer in history, so its commits "
                   "are listed here too.)")
    out.append("")
    out.append(f"Approved ({len(approved)})")
    if not approved:
        out.append("  nothing in a stop class was approved in this window")
    for c in approved:
        out.append(f"  {_line(c)}  ({c.author})")
        out.append(f"      {_why(c)}; approved by {', '.join(c.valid_approvals)}")
    out.extend(_waiting(d))
    out.extend(_prs(d))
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
    out.append(routed_line(d))
    out.append("Review load saved: unmeasured. The routed share above is measured; compare it with how "
               "many commits you read before.")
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
    ap.add_argument("--no-branches", action="store_true",
                    help='skip "Waiting to land" (the remote branches not merged yet)')
    ap.add_argument("--prs", action="store_true",
                    help="list open pull requests with gh (read-only); never fails the run without gh")
    args = ap.parse_args(argv)
    extra = None
    if args.stop_paths is not None:
        extra = [g.strip() for g in args.stop_paths.split(",") if g.strip()]
    d = digest(Path(args.repo), since=args.since, extra_stop_paths=extra, branch=args.branch,
               branches=not args.no_branches, prs=args.prs)
    print(report(d))
    return EXIT[d["state"]]


if __name__ == "__main__":
    sys.exit(main())
