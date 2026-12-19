"""Tests for the release path: scripts/release_notes.py, the release
workflow, and dist/ staying out of the tree.

Each gate is shown clear on a good input, breach on a planted defect, and
cannot-measure (exit 2, never 0) once an input is missing.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import GIT_ENV

REPO = Path(__file__).resolve().parent.parent
NOTES = REPO / "scripts" / "release_notes.py"
RELEASE_YML = REPO / ".github" / "workflows" / "release.yml"
CI_YML = REPO / ".github" / "workflows" / "ci.yml"

CHANGELOG = """# Changelog

Intro text.

## 3.1.0

Added:

- A thing.

## 3.0.0 (unreleased: ships later)

Changed:

- Another thing.

## 2.0.0

- Old thing.
"""


def notes(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(NOTES), "--root", str(root), *args],
                          capture_output=True, text=True, timeout=60)


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    (tmp_path / "VERSION").write_text("3.1.0\n")
    (tmp_path / "CHANGELOG.md").write_text(CHANGELOG)
    return tmp_path


# ------------------------------------------------------------- release_notes.py

def test_prints_the_section_for_version_without_its_heading(tree: Path):
    cp = notes(tree)
    assert cp.returncode == 0, cp.stderr
    assert cp.stdout == "Added:\n\n- A thing.\n"


def test_tag_that_matches_version_is_clear(tree: Path):
    cp = notes(tree, "--tag", "v3.1.0")
    assert cp.returncode == 0 and "- A thing." in cp.stdout


@pytest.mark.parametrize("tag", ["v3.0.0", "3.1.0", "v3.1.0-rc1", "v3.1"])
def test_tag_that_does_not_match_version_breaches(tree: Path, tag: str):
    cp = notes(tree, "--tag", tag)
    assert cp.returncode == 1 and cp.stdout == ""
    assert "is not v3.1.0" in cp.stderr


def test_a_named_older_version_prints_its_section(tree: Path):
    cp = notes(tree, "2.0.0")
    assert cp.returncode == 0 and cp.stdout == "- Old thing.\n"


def test_unreleased_heading_breaches_unless_allowed(tree: Path):
    cp = notes(tree, "3.0.0")
    assert cp.returncode == 1 and "unreleased" in cp.stderr
    cp = notes(tree, "3.0.0", "--allow-unreleased")
    assert cp.returncode == 0 and cp.stdout == "Changed:\n\n- Another thing.\n"


def test_missing_or_empty_section_breaches(tree: Path):
    cp = notes(tree, "9.9.9")
    assert cp.returncode == 1 and "no '## 9.9.9' section" in cp.stderr
    (tree / "CHANGELOG.md").write_text("# Changelog\n\n## 3.1.0\n\n## 3.0.0\n\n- x\n")
    cp = notes(tree)
    assert cp.returncode == 1 and "is empty" in cp.stderr


def test_a_version_prefix_does_not_match_a_longer_version(tree: Path):
    (tree / "CHANGELOG.md").write_text("# Changelog\n\n## 3.1.0.1\n\n- wrong\n\n## 3.1.0\n\n- right\n")
    assert notes(tree).stdout == "- right\n"


@pytest.mark.parametrize("remove", ["VERSION", "CHANGELOG.md"])
def test_missing_input_is_cannot_measure(tree: Path, remove: str):
    (tree / remove).unlink()
    cp = notes(tree)
    assert cp.returncode == 2 and "cannot-measure" in cp.stderr


def test_real_changelog_has_a_section_for_version():
    version = (REPO / "VERSION").read_text().strip()
    cp = notes(REPO, version, "--allow-unreleased")
    assert cp.returncode == 0, cp.stderr
    assert cp.stdout.strip() and "\n## " not in cp.stdout


# ------------------------------------------------------------- the release workflow

def _job_block(text: str) -> str:
    return text.split("\njobs:", 1)[1]


def test_release_runs_on_version_tags_with_write_only_on_its_job():
    text = RELEASE_YML.read_text()
    assert re.search(r"on:\n  push:\n    tags:\n      - \"v\*\.\*\.\*\"\n", text)
    top = text.split("\njobs:", 1)[0]
    assert "permissions:\n  contents: read\n" in top and "write" not in top
    assert "    permissions:\n      contents: write" in _job_block(text)


def test_release_runs_the_three_gates_and_checks_the_tag_before_publishing():
    text = _job_block(RELEASE_YML.read_text())
    # The tag is $TAG (inputs.tag on a dispatch, the pushed tag otherwise):
    # the station cuts its own releases (Commander, 2026-12-19).
    order = ["Dispatch guard", 'release_notes.py --tag "$TAG"', "python scripts/kit_check.py",
             "python -m pytest -q", "python scripts/build_dist.py --check",
             "python scripts/build_dist.py\n", "gh release create"]
    at = [text.find(step) for step in order]
    assert -1 not in at and at == sorted(at), dict(zip(order, at))
    assert 'python-version: "3.12"' in text
    assert "dist/SHA256SUMS" in text and "--notes-file" in text and "--verify-tag" in text
    # A dispatch pins a full SHA already on main and never overwrites a tag.
    assert "^[0-9a-f]{40}$" in text and "already exists" in text and "is not on main" in text


@pytest.mark.parametrize("workflow", [RELEASE_YML, CI_YML], ids=["release", "ci"])
def test_actions_are_pinned_by_full_commit_sha(workflow: Path):
    uses = re.findall(r"uses:\s*(\S+)(.*)", workflow.read_text())
    assert uses
    for ref, rest in uses:
        assert re.fullmatch(r"[\w.-]+/[\w.-]+@[0-9a-f]{40}", ref), ref
        assert re.match(r"\s*# v\d", rest), f"{ref} has no version comment"


# ------------------------------------------------------------- dist/ stays out of the tree

def test_dist_is_ignored_and_never_tracked():
    assert "dist/" in (REPO / ".gitignore").read_text().splitlines()
    cp = subprocess.run(["git", "-C", str(REPO), "ls-files", "--", "dist"], capture_output=True, text=True,
                        env=GIT_ENV, timeout=60)
    if cp.returncode != 0:
        pytest.skip("cannot-measure: not a git clone (an unzipped release has no index)")
    assert cp.stdout == "", "dist/ is committed; releases are built by the release workflow"


def test_licence_is_the_file_github_detects():
    text = (REPO / "LICENSE").read_text()
    assert text.startswith("MIT License") and "Copyright (c) 2026 Evolution Accelerator Inc." in text
    assert not (REPO / "LICENSE-MIT.txt").exists()
    assert 'license-files = ["LICENSE"]' in (REPO / "pyproject.toml").read_text()
