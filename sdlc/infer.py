# SPDX-License-Identifier: MIT
"""Infer what an adoption needs from the target repository itself.

Every value carries its source ("from git symbolic-ref ...") or, when it
could not be found, ``value = None`` and a reason naming what was checked.
Nothing here asks the user, reads the network, or writes anything. Git is
only ever called with local, read-only subcommands.

Keys: project_root, project_name, default_branch, remote, test_runner,
test_command, ci_provider, branch_prefix.

Usage:  python3 -m sdlc.infer <target>
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

KEYS = ("project_root", "project_name", "default_branch", "remote",
        "test_runner", "test_command", "ci_provider", "branch_prefix")


@dataclass
class Value:
    key: str
    value: str | None
    source: str = ""   # where a found value came from
    reason: str = ""   # why an unset value is unset

    @property
    def is_set(self) -> bool:
        return self.value is not None

    def as_dict(self) -> dict:
        if self.is_set:
            return {"value": self.value, "source": self.source}
        return {"value": None, "reason": self.reason}


def _git(root: Path, *args: str) -> str | None:
    try:
        cp = subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                            text=True, timeout=30, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return cp.stdout.strip() if cp.returncode == 0 else None


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _toml_name(text: str, table: str) -> str | None:
    """Find `name = "x"` inside [table] without a TOML parser (stdlib has none before 3.11)."""
    m = re.search(rf"^\[{re.escape(table)}\]\s*$(.*?)(?=^\[|\Z)", text, re.M | re.S)
    if not m:
        return None
    n = re.search(r'^\s*name\s*=\s*["\']([^"\']+)["\']', m.group(1), re.M)
    return n.group(1) if n else None


def infer_root(target: Path) -> Value:
    top = _git(target, "rev-parse", "--show-toplevel")
    if top:
        return Value("project_root", str(Path(top).resolve()), "from git rev-parse --show-toplevel")
    if target.is_dir():
        return Value("project_root", str(target.resolve()), "from the target path (not a git repository)")
    return Value("project_root", None, reason=f"{target} is not a directory")


_SCHEME_RE = re.compile(r"^([A-Za-z][A-Za-z0-9+.-]*)://([^/?#]*)(.*)$", re.S)
_SCP_RE = re.compile(r"^([^/@:]+(?::[^/@]*)?@)?([^/:]+):(?!//)(.*)$", re.S)
_DRIVE_RE = re.compile(r"^[A-Za-z]:[\\/]")


def clean_remote(url: str, name: str = "origin") -> tuple[str, str]:
    """Return (safe value, note). Never returns a credential, query or local path.

    * ``https://user:TOKEN@host/x.git?a=b#c`` -> ``https://host/x.git``: userinfo,
      query and fragment are removed for every scheme except a bare ``ssh://user@``,
      where only a password is removed.
    * ``user:secret@host:x.git`` (scp style) keeps a plain ``user@`` and drops one
      with a password.
    * a local path or ``file://`` URL becomes the remote's name, because a path on
      one machine means nothing in a committed file and may name its owner.
    """
    url = url.strip()
    notes = []
    m = _SCHEME_RE.match(url)
    if m:
        scheme, netloc, rest = m.group(1), m.group(2), m.group(3)
        if scheme.lower() == "file":
            return name, "a local file URL, so only the remote's name is kept"
        if "@" in netloc:
            user, host = netloc.rsplit("@", 1)
            if scheme.lower() in ("ssh", "git+ssh", "ssh+git") and ":" not in user and user:
                netloc = f"{user}@{host}"
            else:
                netloc = host
                notes.append("credentials removed")
        cut = len(rest)
        for ch in "?#":
            i = rest.find(ch)
            if i != -1:
                cut = min(cut, i)
        if cut < len(rest):
            notes.append("query or fragment removed")
        return f"{scheme}://{netloc}{rest[:cut]}", "; ".join(notes)
    if url.startswith(("/", "~", ".", "\\")) or _DRIVE_RE.match(url):
        return name, "a local path, so only the remote's name is kept"
    m = _SCP_RE.match(url)
    if m:
        user, host, path = m.group(1) or "", m.group(2), m.group(3)
        if ":" in user:
            user = ""
            notes.append("credentials removed")
        for ch in "?#":
            if ch in path:
                path = path.split(ch, 1)[0]
                notes.append("query or fragment removed")
        return f"{user}{host}:{path}", "; ".join(notes)
    return name, "not a URL git can name a host in, so only the remote's name is kept"


def _remote_value(url: str, name: str, source: str) -> Value:
    value, note = clean_remote(url, name)
    return Value("remote", value, f"{source} ({note})" if note else source)


def infer_remote(root: Path) -> Value:
    url = _git(root, "remote", "get-url", "origin")
    if url:
        return _remote_value(url, "origin", "from git remote get-url origin")
    names = (_git(root, "remote") or "").split()
    if names:
        url = _git(root, "remote", "get-url", names[0])
        if url:
            return _remote_value(url, names[0], f"from git remote get-url {names[0]} (no origin)")
    if _git(root, "rev-parse", "--git-dir") is None:
        return Value("remote", None, reason="not a git repository")
    return Value("remote", None, reason="git remote lists no remotes")


def infer_default_branch(root: Path) -> Value:
    if _git(root, "rev-parse", "--git-dir") is None:
        return Value("default_branch", None, reason="not a git repository")
    ref = _git(root, "symbolic-ref", "--quiet", "refs/remotes/origin/HEAD")
    if ref:
        return Value("default_branch", ref.rsplit("refs/remotes/origin/", 1)[-1],
                     "from git symbolic-ref refs/remotes/origin/HEAD")
    local = [b for b in (_git(root, "for-each-ref", "--format=%(refname:short)", "refs/heads") or "").splitlines() if b]
    conventional = [b for b in ("main", "master", "trunk") if b in local]
    if len(conventional) == 1:
        return Value("default_branch", conventional[0],
                     "from local branches (the only conventional default branch present)")
    if len(local) == 1:
        return Value("default_branch", local[0], "from local branches (the only branch)")
    if not local:
        head = _git(root, "symbolic-ref", "--quiet", "--short", "HEAD")
        if head:
            return Value("default_branch", head, "from git symbolic-ref HEAD (no commits yet)")
    return Value("default_branch", None,
                 reason=f"no origin/HEAD and {len(local)} local branches with no single conventional default")


def infer_name(root: Path, remote: Value) -> Value:
    text = _read(root / "pyproject.toml")
    if text:
        n = _toml_name(text, "project") or _toml_name(text, "tool.poetry")
        if n:
            return Value("project_name", n, "from pyproject.toml")
    pkg = root / "package.json"
    if pkg.exists():
        try:
            n = json.loads(_read(pkg)).get("name")
        except (ValueError, AttributeError):
            n = None
        if isinstance(n, str) and n:
            return Value("project_name", n, "from package.json")
    n = _toml_name(_read(root / "Cargo.toml"), "package")
    if n:
        return Value("project_name", n, "from Cargo.toml")
    m = re.search(r"^module\s+(\S+)", _read(root / "go.mod"), re.M)
    if m:
        return Value("project_name", m.group(1).rstrip("/").rsplit("/", 1)[-1], "from go.mod")
    if remote.is_set and ("/" in remote.value or ":" in remote.value):  # a URL, not a bare remote name
        base = re.sub(r"\.git$", "", remote.value.rstrip("/")).rsplit("/", 1)[-1].rsplit(":", 1)[-1]
        if base:
            return Value("project_name", base, "from the remote URL")
    return Value("project_name", root.name, "from the directory name")


def _pytest_marker(root: Path) -> str | None:
    if (root / "pytest.ini").exists():
        return "pytest.ini"
    if "[tool.pytest" in _read(root / "pyproject.toml"):
        return "pyproject.toml [tool.pytest]"
    if "[tool:pytest]" in _read(root / "setup.cfg"):
        return "setup.cfg [tool:pytest]"
    if "[pytest]" in _read(root / "tox.ini"):
        return "tox.ini [pytest]"
    if (root / "conftest.py").exists():
        return "conftest.py"
    for d in ("tests", "test"):
        p = root / d
        if p.is_dir() and (any(p.rglob("test_*.py")) or any(p.rglob("*_test.py"))):
            return f"{d}/ holds test_*.py files"
    return None


def python_on_path() -> tuple[str, str]:
    """('python' or 'python3', a note). python3 when PATH has python3 and no python
    (a Mac with only the system Python, for one)."""
    if shutil.which("python") is None and shutil.which("python3"):
        return "python3", " (used python3: no `python` on PATH)"
    return "python", ""


def infer_tests(root: Path) -> tuple[Value, Value]:
    found: list[tuple[str, str, str]] = []  # (runner, command, source)
    marker = _pytest_marker(root)
    if marker:
        py, note = python_on_path()
        found.append(("pytest", f"{py} -m pytest", f"from {marker}{note}"))
    pkg = root / "package.json"
    if pkg.exists():
        try:
            script = (json.loads(_read(pkg)).get("scripts") or {}).get("test")
        except (ValueError, AttributeError):
            script = None
        if isinstance(script, str) and script and "no test specified" not in script:
            tool = "pnpm" if (root / "pnpm-lock.yaml").exists() else "yarn" if (root / "yarn.lock").exists() else "npm"
            found.append((tool, f"{tool} test", "from package.json scripts.test"))
    for mk in ("GNUmakefile", "Makefile", "makefile"):
        if re.search(r"^test\s*:", _read(root / mk), re.M):
            found.append(("make", "make test", f"from the test target in {mk}"))
            break
    if (root / "Cargo.toml").exists():
        found.append(("cargo", "cargo test", "from Cargo.toml"))
    if (root / "go.mod").exists():
        found.append(("go", "go test ./...", "from go.mod"))
    if not found:
        why = ("no test runner found (checked pytest config and tests/, package.json scripts.test, "
               "a Makefile test target, Cargo.toml, go.mod)")
        return Value("test_runner", None, reason=why), Value("test_command", None, reason=why)
    runner, cmd, src = found[0]
    if len(found) > 1:
        src += "; also found " + ", ".join(f[0] for f in found[1:])
    return Value("test_runner", runner, src), Value("test_command", cmd, src)


CI_FILES = (
    (".github/workflows", "github-actions"),
    (".gitlab-ci.yml", "gitlab-ci"),
    ("bitbucket-pipelines.yml", "bitbucket-pipelines"),
    (".circleci/config.yml", "circleci"),
    ("azure-pipelines.yml", "azure-pipelines"),
    ("Jenkinsfile", "jenkins"),
)


def infer_ci(root: Path) -> Value:
    hits = []
    for rel, name in CI_FILES:
        p = root / rel
        if p.is_dir():
            if any(p.glob("*.yml")) or any(p.glob("*.yaml")):
                hits.append((name, rel))
        elif p.exists():
            hits.append((name, rel))
    if not hits:
        return Value("ci_provider", None, reason="no CI configuration found (checked "
                     + ", ".join(r for r, _ in CI_FILES) + ")")
    src = f"from {hits[0][1]}"
    if len(hits) > 1:
        src += "; also found " + ", ".join(h[0] for h in hits[1:])
    return Value("ci_provider", hits[0][0], src)


def infer_branch_prefix(root: Path, default: Value) -> Value:
    out = _git(root, "for-each-ref", "--format=%(refname:short)", "refs/heads", "refs/remotes")
    if out is None:
        return Value("branch_prefix", None, reason="not a git repository")
    names = set()
    for ref in out.splitlines():
        if ref.startswith("origin/"):
            ref = ref[len("origin/"):]
        if ref and ref not in ("HEAD", "origin", default.value):
            names.add(ref)
    prefixes = Counter(n.split("/", 1)[0] + "/" for n in names if "/" in n)
    if prefixes:
        (best, n), *rest = prefixes.most_common()
        if n >= 2 and (not rest or rest[0][1] < n):
            return Value("branch_prefix", best, f"from {n} branches named {best}*")
    return Value("branch_prefix", None,
                 reason=f"no prefix shared by two or more of {len(names)} non-default branches")


STANDING_ORDERS_DEFAULT = "docs/standing-orders.md"
_ORDERS_LINE_RE = re.compile(r"^- Standing orders live at:[ \t]*(.*?)[ \t]*$", re.M)


def infer_standing_orders_path(target: str | Path) -> Value:
    """Where the standing orders live: the value already in the target's
    AGENTS.md overlay line, else the default (docs/standing-orders.md).

    Not one of KEYS: only the prose installer fills this slot, so adopt.py's
    record of inferred values does not change.
    """
    m = _ORDERS_LINE_RE.search(_read(Path(target) / "AGENTS.md"))
    if m:
        v = m.group(1).strip().strip("`").strip()
        if v and "{" + "{" not in v:
            return Value("standing_orders_path", v, "from AGENTS.md (its existing value)")
    return Value("standing_orders_path", STANDING_ORDERS_DEFAULT, "default")


def infer(target: str | Path) -> dict[str, Value]:
    target = Path(target)
    root_v = infer_root(target)
    if not root_v.is_set:
        return {k: (root_v if k == "project_root" else Value(k, None, reason=root_v.reason)) for k in KEYS}
    root = Path(root_v.value)
    remote = infer_remote(root)
    default = infer_default_branch(root)
    runner, command = infer_tests(root)
    values = {
        "project_root": root_v,
        "project_name": infer_name(root, remote),
        "default_branch": default,
        "remote": remote,
        "test_runner": runner,
        "test_command": command,
        "ci_provider": infer_ci(root),
        "branch_prefix": infer_branch_prefix(root, default),
    }
    return {k: values[k] for k in KEYS}


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    for k, v in infer(argv[0] if argv else ".").items():
        print(f"{k:15} {v.value if v.is_set else 'unset'}  ({v.source or v.reason})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
