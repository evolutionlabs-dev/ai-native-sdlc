# SPDX-License-Identifier: MIT
"""Shared helpers. Every test builds its own repository under pytest's tmp_path;
nothing reads or writes the kit's own tree except to import it."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

KIT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(KIT))

# Hermetic git: no user or system config, a fixed identity, and the kit on the
# import path so `python3 -m sdlc.*` runs from inside the temporary repository.
GIT_ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
           "PYTHONPATH": str(KIT), "PYTHONDONTWRITEBYTECODE": "1"}

# The interpreter name infer writes into a test command: python, or python3
# when PATH has python3 and no python.
from sdlc.infer import python_on_path  # noqa: E402

PY = python_on_path()[0]


def git(root: Path, *args: str) -> str:
    cp = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                        env=GIT_ENV, check=True)
    return cp.stdout


def make_repo(root: Path, files: dict, remote: str | None = "https://github.com/example/widget.git") -> Path:
    root.mkdir(parents=True, exist_ok=True)
    git(root, "init", "-q", "-b", "main")
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    git(root, "add", "-A")
    git(root, "commit", "-q", "--allow-empty", "-m", "init")
    if remote:
        git(root, "remote", "add", "origin", remote)
    return root


def run_adopt(target: Path, *extra: str, rules: Path | None = FIXTURES / "upstream.yaml"):
    args = [sys.executable, str(KIT / "adopt.py"), str(target)]
    if rules is not None:
        args += ["--rules", str(rules)]
    return subprocess.run(args + list(extra), capture_output=True, text=True, env=GIT_ENV,
                          stdin=subprocess.DEVNULL, cwd=target)


def run_module(module: str, *args: str, cwd: Path):
    return subprocess.run([sys.executable, "-m", module, *args], capture_output=True, text=True,
                          env=GIT_ENV, cwd=cwd, stdin=subprocess.DEVNULL)


@pytest.fixture
def py_repo(tmp_path):
    return make_repo(tmp_path / "widget", {
        "pytest.ini": "[pytest]\n",
        "tests/test_a.py": "def test_a():\n    assert True\n",
        ".github/workflows/ci.yml": "on: push\n",
    })


@pytest.fixture
def bare_repo(tmp_path):
    return make_repo(tmp_path / "notes", {"README.md": "# notes\n"}, remote=None)
