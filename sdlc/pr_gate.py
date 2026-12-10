#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""The server-side gate for a pull request: a stop class waits for a person.

    python3 .sdlc/pr_gate.py --base SHA --head SHA [--pr N] [--repo OWNER/NAME]
                             [--reviews-json FILE] [--pr-author LOGIN]
                             [--stop-paths GLOB,...] [--event FILE] [REPO]
    python3 -m sdlc.pr_gate ...   (from the kit: the same code)

The CI workflow (``.github/workflows/sdlc-gate.yml``, written by
``install.sh <repo> --ci``) runs it as the ``stop-classes`` job on every
pull request event and every review.

It reads the commits in ``BASE..HEAD`` and classifies each one exactly as
the pre-push hook and the digest do, with the digest's own code (it imports
``digest.py`` from its own folder, so the two cannot drift):

  - a ``Stop-Class:`` trailer;
  - a path matching a stop path glob, in any case. The globs are the union
    of ``.sdlc/stop-paths`` (and ``stop_paths:`` in ``.sdlc/overlay.yaml``)
    at HEAD and at BASE, plus ``--stop-paths``, so a pull request cannot
    empty the list that judges it;
  - a gate change: a change to ``.sdlc/stop-paths``, ``.sdlc/digest.py``,
    ``.sdlc/pr_gate.py`` or ``.github/workflows/sdlc-gate.yml``.

An ``Approved-by:`` trailer does not count here: anyone can write one. On
the server only a review counts.

With no stop-class commit, the result is clear. With any, it reads the
pull request's reviews, by default with
``gh api repos/{repo}/pulls/{pr}/reviews`` (gh is on GitHub's runners and
uses GH_TOKEN), or from ``--reviews-json FILE`` (a JSON list in the same
shape, from any host). It takes each reviewer's latest state, ignoring
COMMENTED and PENDING as GitHub does, so an approval followed by "changes
requested" is not an approval. An approval given while the pull request had
another head commit (its ``commit_id``) is stale and does not count: a
commit pushed after the review was never reviewed.

It is clear only when some reviewer whose latest state is APPROVED is
neither the pull request's author nor the author (GitHub login, name or
email, any case) of any stop-class commit. Otherwise it is a breach:
"needs you: N stop-class commit(s); approve the pull request as a person
who wrote none of them".

The pull request's number, author, base and head come from the flags, else
from the event file GitHub writes (``$GITHUB_EVENT_PATH``), else, for the
author, from ``gh api repos/{repo}/pulls/{pr}``. The repository comes from
``--repo``, else ``$GITHUB_REPOSITORY``. With gh, each commit's GitHub login
comes from ``gh api repos/{repo}/pulls/{pr}/commits``; without it, from a
``users.noreply.github.com`` email.

A markdown summary goes to stdout, and is appended to
``$GITHUB_STEP_SUMMARY`` when that is set.

States and exit codes:
  0  clear           no stop-class commit, or one approved by a person who
                     wrote none of them
  1  breach          a stop-class commit, and no such approval
  2  cannot-measure  no git, BASE or HEAD not in this clone's history (check
                     out with fetch-depth: 0), a stop-paths file that cannot
                     be read, gh missing or failing, or a review list or pull
                     request author that cannot be read. It fails the check:
                     cannot-measure is never clear.

Limits: GitHub cannot tell a person's account from an agent's. An agent with
its own account that wrote none of the commits can approve; branch
protection's "restrict who can approve" (or CODEOWNERS with required
code-owner review) narrows that. A pull request can edit the workflow that
runs this; the workflow runs BASE's copy of this file, and a workflow
change is itself a gate change, but back it with CODEOWNERS on
``.github/workflows/``.

Read-only. Standard library, local read-only git, and read-only ``gh api``
calls. Installed beside ``.sdlc/digest.py``; it needs no kit and no pip.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # leave no __pycache__ in the repository it judges
try:  # in the kit, as sdlc.pr_gate
    from . import digest as _d
except ImportError:  # installed: .sdlc/pr_gate.py beside .sdlc/digest.py
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        import digest as _d  # type: ignore[no-redef]
    except ImportError:
        _d = None

CLEAR, BREACH, CANNOT = "clear", "breach", "cannot-measure"
EXIT = {CLEAR: 0, BREACH: 1, CANNOT: 2}
COUNTED_STATES = ("APPROVED", "CHANGES_REQUESTED", "DISMISSED")  # COMMENTED and PENDING do not change a decision
NOREPLY_RE = re.compile(r"^(?:\d+\+)?([^@]+)@users\.noreply\.github\.com$", re.I)


class CannotMeasure(Exception):
    pass


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=120, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise CannotMeasure(f"git could not run ({exc})")


def _commit(root: Path, rev: str, which: str) -> str:
    if not rev or rev.startswith("-"):
        raise CannotMeasure(f"no {which} commit was given (pass --{which} SHA)")
    cp = _git(root, "rev-parse", "--verify", "-q", rev + "^{commit}")
    if cp.returncode != 0:
        raise CannotMeasure(f"the {which} commit {rev} is not in this clone's history; check out with "
                            "fetch-depth: 0 (or git fetch it) so the pull request's commits can be read")
    return cp.stdout.strip()


# ---------------------------------------------------------------- stop paths

def _file_at(root: Path, rev: str, rel: str) -> str | None:
    """The text of rel at rev, or None when it does not exist there."""
    if _git(root, "cat-file", "-e", f"{rev}:{rel}").returncode != 0:
        return None
    cp = _git(root, "show", f"{rev}:{rel}")
    if cp.returncode != 0:
        raise CannotMeasure(f"{rel} at {rev[:7]} could not be read, so its stop paths are unknown")
    return cp.stdout


def stop_paths_at(root: Path, revs: list[tuple[str, str]],
                  extra: list[str] | None = None) -> tuple[list[str], list[str]]:
    """(globs, sources): the union of .sdlc/stop-paths and the overlay's stop_paths at each
    (label, rev), plus extra."""
    globs, sources = [], []
    for label, rev in revs:
        text = _file_at(root, rev, _d.STOP_PATHS_REL)
        if text is not None:
            globs += _d.parse_stop_paths(text)
            sources.append(f"{label}:{_d.STOP_PATHS_REL}")
        text = _file_at(root, rev, _d.OVERLAY_REL)
        if text is not None:
            try:
                found = _d.overlay_stop_paths(text)
            except _d.CannotMeasure as exc:
                raise CannotMeasure(f"{label}: {exc}")
            if found is not None:
                globs += found
                sources.append(f"{label}:{_d.OVERLAY_REL}")
    if extra:
        globs += extra
        sources.append("--stop-paths")
    seen, out = set(), []
    for g in globs:
        if _d.normalize(g) and g not in seen:
            seen.add(g)
            out.append(g)
    return out, sources


def classify_range(root: Path, base: str, head: str, extra: list[str] | None = None) -> dict:
    """{'commits', 'flagged', 'stop_paths', 'sources'} for the commits in base..head.

    Classification is the digest's (read_commits and classify), so the hook,
    the digest and this gate read a commit the same way."""
    globs, sources = stop_paths_at(root, [("head", head), ("base", base)], extra)
    try:
        commits = _d.read_commits(root, [f"{base}..{head}"])
    except _d.CannotMeasure as exc:
        raise CannotMeasure(str(exc))
    _d.classify(commits, globs)
    return {"commits": commits, "flagged": [c for c in commits if c.flagged],
            "stop_paths": globs, "sources": sources}


# ---------------------------------------------------------------- the host

def _event(path: str | None) -> dict:
    if not path:
        return {}
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _json_values(text: str) -> list:
    """Every JSON value in text, one after another (gh --paginate prints one per page), flattened."""
    dec, i, out = json.JSONDecoder(), 0, []
    text = text.strip()
    while i < len(text):
        value, end = dec.raw_decode(text, i)
        out.extend(value if isinstance(value, list) else [value])
        i = end
        while i < len(text) and text[i].isspace():
            i += 1
    return out


def gh_api(path: str, paginate: bool = False):
    gh = shutil.which("gh")
    if not gh:
        raise CannotMeasure("gh is not on PATH, so the pull request's reviews cannot be read (install gh, "
                            "or pass --reviews-json FILE)")
    args = [gh, "api", "-H", "Accept: application/vnd.github+json"] + (["--paginate"] if paginate else []) + [path]
    try:
        cp = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace",
                            timeout=120, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise CannotMeasure(f"gh could not run ({exc})")
    if cp.returncode != 0:
        first = (cp.stderr.strip().splitlines() or ["no reason given"])[0]
        raise CannotMeasure(f"gh api {path} failed: {first}")
    try:
        values = _json_values(cp.stdout)
    except ValueError:
        raise CannotMeasure(f"gh api {path} did not return JSON")
    return values if paginate else (values[0] if len(values) == 1 else values)


def _login(user) -> str:
    if isinstance(user, dict):
        return str(user.get("login") or user.get("name") or "")
    return str(user or "")


def read_reviews(path: str) -> list:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise CannotMeasure(f"--reviews-json {path} could not be read as JSON ({exc})")
    if not isinstance(data, list):
        raise CannotMeasure(f"--reviews-json {path} is not a JSON list of reviews")
    return data


def latest_states(reviews: list) -> dict:
    """login (as written) -> its latest counted review: {'state', 'commit_id'}. Order: submitted_at,
    then the list's own order. COMMENTED and PENDING never change a reviewer's decision."""
    rows = []
    for i, r in enumerate(reviews):
        if not isinstance(r, dict):
            continue
        login = _login(r.get("user")) or str(r.get("login") or r.get("author") or "")
        state = str(r.get("state") or "").upper()
        if login and state in COUNTED_STATES:
            rows.append((str(r.get("submitted_at") or ""), i, login, state, str(r.get("commit_id") or "")))
    rows.sort(key=lambda t: (t[0], t[1]))
    out: dict[str, dict] = {}
    for _, _, login, state, commit_id in rows:
        out.pop(next((k for k in out if k.lower() == login.lower()), login), None)
        out[login] = {"state": state, "commit_id": commit_id}
    return out


def _identities(c, logins: dict) -> set[str]:
    """Every way a commit's author can appear as a reviewer: login, name, email, noreply login."""
    ids = {c.author.strip().lower(), c.email.strip().lower()}
    m = NOREPLY_RE.match(c.email.strip())
    if m:
        ids.add(m.group(1).lower())
    if logins.get(c.sha):
        ids.add(logins[c.sha].lower())
    return {i for i in ids if i}


# ---------------------------------------------------------------- the gate

def gate(root: Path, base: str | None, head: str | None, pr: int | None = None, repo: str | None = None,
         reviews_json: str | None = None, pr_author: str | None = None, event: str | None = None,
         extra: list[str] | None = None) -> dict:
    """{'state', 'reason', ...}. Never raises: a missing input is cannot-measure."""
    ev = _event(event)
    pull = ev.get("pull_request") if isinstance(ev.get("pull_request"), dict) else {}
    base = base or ((pull.get("base") or {}).get("sha") if isinstance(pull.get("base"), dict) else None)
    head = head or ((pull.get("head") or {}).get("sha") if isinstance(pull.get("head"), dict) else None)
    pr = pr or pull.get("number")
    repo = repo or os.environ.get("GITHUB_REPOSITORY") or (ev.get("repository") or {}).get("full_name")
    pr_author = pr_author or _login(pull.get("user")) or None
    out = {"state": CANNOT, "reason": "", "pr": pr, "repo": repo, "base": base, "head": head,
           "commits": [], "flagged": [], "reviews": {}, "verdicts": [], "stop_paths": [], "sources": [],
           "reviews_from": ""}
    try:
        if _d is None:
            raise CannotMeasure("digest.py is not beside pr_gate.py, and the gate classifies with its code; "
                                "re-run install.sh --ci")
        top = _git(Path(root), "rev-parse", "--show-toplevel")
        if top.returncode != 0:
            raise CannotMeasure(f"{root} is not a git repository")
        root = Path(top.stdout.strip())
        base = _commit(root, base or "", "base")
        head = _commit(root, head or "", "head")
        out.update(base=base, head=head)
        out.update(classify_range(root, base, head, extra))
        flagged = out["flagged"]
        if not flagged:
            out.update(state=CLEAR, reason=f"no stop-class commit in {len(out['commits'])} commit(s)")
            return out
        logins: dict[str, str] = {}
        if reviews_json:
            reviews = read_reviews(reviews_json)
            out["reviews_from"] = f"--reviews-json {reviews_json}"
        else:
            if not repo or not pr:
                raise CannotMeasure("the repository or the pull request number is unknown (pass --repo and "
                                    "--pr, or run in a pull_request workflow)")
            reviews = gh_api(f"repos/{repo}/pulls/{pr}/reviews?per_page=100", paginate=True)
            out["reviews_from"] = f"gh api repos/{repo}/pulls/{pr}/reviews"
            for row in gh_api(f"repos/{repo}/pulls/{pr}/commits?per_page=100", paginate=True):
                if isinstance(row, dict) and row.get("sha") and _login(row.get("author")):
                    logins[row["sha"]] = _login(row.get("author"))
        if not pr_author:
            if not repo or not pr:
                raise CannotMeasure("the pull request's author is unknown (pass --pr-author LOGIN, or run in a "
                                    "pull_request workflow)")
            row = gh_api(f"repos/{repo}/pulls/{pr}")
            pr_author = _login(row.get("user")) if isinstance(row, dict) else ""
            if not pr_author:
                raise CannotMeasure(f"gh api repos/{repo}/pulls/{pr} named no author")
    except CannotMeasure as exc:
        out.update(state=CANNOT, reason=str(exc))
        return out
    out["pr_author"] = pr_author
    excluded: dict[str, str] = {pr_author.lower(): "is the pull request's author"}
    for c in flagged:
        for i in _identities(c, logins):
            excluded.setdefault(i, f"wrote stop-class commit {c.short}")
    states = latest_states(reviews)
    out["reviews"] = states
    valid = []
    for login, r in states.items():
        if r["state"] != "APPROVED":
            why = f"latest review is {r['state']}"
        elif r["commit_id"] and r["commit_id"] != head:
            why = f"approved an earlier head ({r['commit_id'][:7]}); a commit came after the review"
        elif login.lower() in excluded:
            why = excluded[login.lower()]
        else:
            why = ""
            valid.append(login)
        out["verdicts"].append((login, r["state"], why))
    n = len(flagged)
    if valid:
        out.update(state=CLEAR, reason=f"{n} stop-class commit(s), approved by {', '.join(valid)}, "
                                       "who wrote none of them")
    else:
        out.update(state=BREACH, reason=f"needs you: {n} stop-class commit(s); approve the pull request as a "
                                        "person who wrote none of them")
    return out


# ---------------------------------------------------------------- report

def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def report(r: dict) -> str:
    title = f"pull request #{r['pr']}" if r.get("pr") else "this pull request"
    out = [f"## Stop classes: {r['state']}", ""]
    if r["state"] == CANNOT:
        out += [f"cannot-measure: {r['reason']}.", "",
                "The check fails: cannot-measure is never clear."]
        return "\n".join(out) + "\n\n" + f"pr_gate: {CANNOT}: {r['reason']}"
    flagged = r["flagged"]
    if not flagged:
        out.append(f"No commit in {title} is in a stop class ({len(r['commits'])} commit(s) read).")
    else:
        out += [r["reason"] if r["state"] == BREACH else f"clear: {r['reason']}.", "",
                "| Commit | Author | Why |", "|---|---|---|"]
        for c in flagged:
            out.append(f"| `{c.short}` {_cell(c.subject)} | {_cell(c.author)} | {_cell(_d._why(c))} |")
        out += ["", f"Reviews (latest counted state per reviewer, from {r['reviews_from']}; "
                    f"pull request author: {r.get('pr_author') or 'unknown'}):"]
        if not r["verdicts"]:
            out.append("- none yet")
        for login, state, why in r["verdicts"]:
            out.append(f"- {login}: {state}" + (f" (does not count: {why})" if why else " (counts)"))
        out += ["", "An `Approved-by:` trailer does not count here: anyone can write one. Only a review on "
                    "the pull request counts."]
    sp = ", ".join(f"`{g}`" for g in r["stop_paths"]) or "none"
    src = ", ".join(r["sources"]) or "no .sdlc/stop-paths at the head or the base"
    out += ["", f"Stop paths: {sp} (from {src}; any case). Gate changes "
                f"({', '.join(_d.GATE_FILES)}) are always a stop class."]
    return "\n".join(out) + "\n\n" + f"pr_gate: {r['state']}: {r['reason']}"


def _prog() -> str:
    here = Path(__file__).resolve()
    return "python3 .sdlc/pr_gate.py" if here.parent.name == ".sdlc" else "python3 -m sdlc.pr_gate"


def main(argv: list[str] | None = None) -> int:
    first, _, rest = __doc__.strip().partition("\n")
    ap = argparse.ArgumentParser(prog=_prog(), description=first, epilog=rest,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo_dir", nargs="?", default=".", metavar="REPO",
                    help="the repository (default: the current directory)")
    ap.add_argument("--base", metavar="SHA", help="the base commit (default: from the event file)")
    ap.add_argument("--head", metavar="SHA", help="the head commit (default: from the event file)")
    ap.add_argument("--pr", type=int, metavar="N", help="the pull request number (default: from the event file)")
    ap.add_argument("--repo", metavar="OWNER/NAME", help="the repository on the host (default: $GITHUB_REPOSITORY)")
    ap.add_argument("--reviews-json", metavar="FILE", help="read the reviews from FILE instead of gh api")
    ap.add_argument("--pr-author", metavar="LOGIN", help="the pull request's author (default: the event file, "
                                                         "else gh api)")
    ap.add_argument("--stop-paths", metavar="GLOB,...", help="comma-separated globs added to the stop paths")
    ap.add_argument("--event", metavar="FILE", default=os.environ.get("GITHUB_EVENT_PATH"),
                    help="the event file (default: $GITHUB_EVENT_PATH)")
    args = ap.parse_args(argv)
    extra = [g.strip() for g in args.stop_paths.split(",") if g.strip()] if args.stop_paths else None
    r = gate(Path(args.repo_dir), args.base, args.head, pr=args.pr, repo=args.repo,
             reviews_json=args.reviews_json, pr_author=args.pr_author, event=args.event, extra=extra)
    text = report(r)  # a cannot-measure report never needs digest.py
    print(text)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        try:
            with open(summary, "a", encoding="utf-8") as fh:
                fh.write(text + "\n")
        except OSError as exc:
            print(f"pr_gate: could not write $GITHUB_STEP_SUMMARY ({exc})", file=sys.stderr)
    return EXIT[r["state"]]


if __name__ == "__main__":
    sys.exit(main())
