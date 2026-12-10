# SPDX-License-Identifier: MIT
import json

from conftest import git, make_repo
from sdlc.infer import infer


def test_py_repo_infers_everything(py_repo):
    v = infer(py_repo)
    assert v["default_branch"].value == "main"
    assert v["remote"].value.endswith("example/widget.git")
    assert v["project_name"].value == "widget"
    assert v["test_runner"].value == "pytest"
    assert v["test_command"].value == "python -m pytest"
    assert v["ci_provider"].value == "github-actions"
    for k, val in v.items():
        assert val.source or val.reason, k  # every value says where it came from or why not


def test_no_tests_is_unset_with_reason(bare_repo):
    v = infer(bare_repo)
    assert v["test_command"].value is None
    assert "no test runner found" in v["test_command"].reason
    assert v["remote"].value is None and "no remotes" in v["remote"].reason
    assert v["ci_provider"].value is None
    assert v["project_name"].value == "notes"  # directory name fallback


def test_other_runners(tmp_path):
    cases = {
        "js": ({"package.json": json.dumps({"name": "jsapp", "scripts": {"test": "jest"}})}, "npm test", "jsapp"),
        "make": ({"Makefile": "build:\n\ttrue\ntest:\n\ttrue\n"}, "make test", None),
        "rust": ({"Cargo.toml": '[package]\nname = "crab"\n'}, "cargo test", "crab"),
        "go": ({"go.mod": "module example.com/x/gopher\n"}, "go test ./...", "gopher"),
    }
    for name, (files, cmd, pname) in cases.items():
        v = infer(make_repo(tmp_path / name, files, remote=None))
        assert v["test_command"].value == cmd, name
        if pname:
            assert v["project_name"].value == pname, name


def test_npm_default_stub_is_not_a_runner(tmp_path):
    stub = {"name": "x", "scripts": {"test": 'echo "Error: no test specified" && exit 1'}}
    v = infer(make_repo(tmp_path / "s", {"package.json": json.dumps(stub)}, remote=None))
    assert v["test_command"].value is None


def test_origin_head_wins_and_branch_prefix(tmp_path):
    r = make_repo(tmp_path / "r", {"a.txt": "a"})
    git(r, "update-ref", "refs/remotes/origin/trunk", "HEAD")
    git(r, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
    for b in ("feat/one", "feat/two", "fix/three"):
        git(r, "branch", b)
    v = infer(r)
    assert v["default_branch"].value == "trunk"
    assert "origin/HEAD" in v["default_branch"].source
    assert v["branch_prefix"].value == "feat/"


def test_not_a_git_repo(tmp_path):
    d = tmp_path / "plain"
    d.mkdir()
    v = infer(d)
    assert v["default_branch"].value is None and "not a git repository" in v["default_branch"].reason
    assert v["project_root"].is_set
