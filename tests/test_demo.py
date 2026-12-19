# SPDX-License-Identifier: MIT
"""install.sh --demo: a throwaway repository where the hook blocks red tests
and a stop path, lets green through, and counts a person's approval."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from conftest import KIT

import install

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="the demo needs git")


def run_demo(*args, env=None):
    return subprocess.run(["bash", str(KIT / "install.sh"), "--demo", *map(str, args)], capture_output=True,
                          text=True, env=env or dict(os.environ), timeout=120)


def demo_dir(out: str) -> Path:
    return Path(re.search(r"temporary directory: (\S+)", out).group(1))


def test_demo_runs_every_step_on_one_screen_and_removes_its_directory(tmp_path):
    # An approval left in your shell must not leak in: the demo would then block nothing.
    cp = run_demo(env={**os.environ, "SDLC_APPROVED": "you", "GIT_AUTHOR_NAME": "someone"})
    out = cp.stdout
    assert cp.returncode == 0, out + cp.stderr
    for want in ("BLOCKED: breach: the tests failed",
                 "went through: clear: the tests passed.",
                 "BLOCKED: needs you:",
                 "why: touches docs/public/pricing.md (stop path docs/public/*)",
                 "went through: stop classes: 1 commit(s) approved by an Approved-by: trailer.",
                 "Approved-by: you; the push went through",
                 "Approved (2)",
                 "digest: clear",
                 "./install.sh /path/to/your-repo --hook --commit"):
        assert want in out, (want, out)
    assert out.index("breach") < out.index("clear: the tests") < out.index("needs you:") < out.index("Approved (2)")
    root = demo_dir(out)
    # A path the platform chose (macOS: /private/var/folders/...) does not count against the cap.
    lines = out.replace(str(root), "<demo>").splitlines()
    assert len(lines) < 45 and max(len(line) for line in lines) <= 110, out
    assert out.splitlines()[-1] == f"Removed {root}. Pass --keep to look around first."
    assert not root.exists()


def test_demo_keep_keeps_the_directory_and_ignores_a_target(tmp_path):
    target = tmp_path / "yours"
    target.mkdir()
    cp = run_demo(target, "--keep")
    assert cp.returncode == 0, cp.stdout + cp.stderr
    assert f"{target} is not touched" in cp.stdout and not any(target.iterdir())
    root = demo_dir(cp.stdout)
    try:
        assert f"Kept {root} (--keep)" in cp.stdout
        assert (root / "shop" / ".git" / "hooks" / "pre-push").is_file()
        assert (root / "remote.git").is_dir()
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_demo_fails_when_the_hook_blocks_nothing(monkeypatch):
    # A hook that lets every push through: the demo must say so and exit non-zero, so CI can use it.
    monkeypatch.setattr(install, "HOOK", "#!/bin/sh\n# ai-native-sdlc-kit: pre-push hook\n"
                                         "TEST_CMD=@TEST_CMD@\nDEFAULT_BRANCH=@DEFAULT_BRANCH@\nexit 0\n")
    before = dict(os.environ)
    out: list[str] = []
    assert install.demo(say=out.append) == 1
    text = "\n".join(out)
    assert "demo: FAILED: step 1: the push went through" in text, text
    assert "--hook --commit" not in text  # no claim that it worked
    assert not demo_dir(text).exists()
    assert dict(os.environ) == before  # the demo puts your environment back


def test_demo_needs_git(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: None)
    out: list[str] = []
    assert install.demo(say=out.append) == 2
    assert "cannot-measure: git is not on PATH" in out[0]
