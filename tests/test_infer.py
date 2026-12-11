# SPDX-License-Identifier: MIT
import json

from conftest import PY, git, make_repo
from sdlc.infer import infer


def test_py_repo_infers_everything(py_repo):
    v = infer(py_repo)
    assert v["default_branch"].value == "main"
    assert v["remote"].value.endswith("example/widget.git")
    assert v["project_name"].value == "widget"
    assert v["test_runner"].value == "pytest"
    assert v["test_command"].value == f"{PY} -m pytest"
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


def test_remote_urls_lose_credentials_queries_and_local_paths():
    from sdlc.infer import clean_remote
    cases = {
        "https://user:TOKEN@host/x.git": "https://host/x.git",
        "https://TOKEN@github.com/a/b.git?x=1#frag": "https://github.com/a/b.git",
        "http://host/x.git?token=SECRET": "http://host/x.git",
        "ssh://git@host/x.git": "ssh://git@host/x.git",
        "ssh://git:TOKEN@host/x.git": "ssh://host/x.git",
        "git@github.com:a/b.git": "git@github.com:a/b.git",
        "me:TOKEN@host:a/b.git": "host:a/b.git",
        "/home/someone/repo.git": "origin",
        "file:///srv/repo.git": "origin",
        "../sibling": "origin",
    }
    for url, want in cases.items():
        got, note = clean_remote(url)
        assert got == want, (url, got)
        assert "TOKEN" not in got and "SECRET" not in got


def test_a_token_remote_is_inferred_clean(tmp_path):
    r = make_repo(tmp_path / "t", {"a.txt": "a"}, remote="https://user:TOKEN@host/x.git")
    v = infer(r)
    assert v["remote"].value == "https://host/x.git" and "credentials removed" in v["remote"].source
    assert v["project_name"].value == "x"


def test_a_local_path_remote_is_kept_by_name_only(tmp_path):
    other = make_repo(tmp_path / "other", {"a.txt": "a"}, remote=None)
    r = make_repo(tmp_path / "local", {"a.txt": "a"}, remote=str(other))
    v = infer(r)
    assert v["remote"].value == "origin" and str(tmp_path) not in v["remote"].value
    assert v["project_name"].value == "local"  # never named after the remote's bare name


def test_test_command_names_the_python_on_path(py_repo, monkeypatch):
    import sdlc.infer as mod
    only3 = {"python3": "/usr/bin/python3"}
    monkeypatch.setattr(mod.shutil, "which", lambda name: only3.get(name))
    v = infer(py_repo)["test_command"]
    assert v.value == "python3 -m pytest" and "(used python3: no `python` on PATH)" in v.source
    both = {"python": "/usr/bin/python", "python3": "/usr/bin/python3"}
    monkeypatch.setattr(mod.shutil, "which", lambda name: both.get(name))
    assert infer(py_repo)["test_command"].value == "python -m pytest"


def test_standing_orders_path_defaults_unless_agents_md_holds_a_value(tmp_path):
    from sdlc.infer import infer_standing_orders_path
    v = infer_standing_orders_path(tmp_path)
    assert (v.value, v.source) == ("docs/standing-orders.md", "default")
    slot = "{" + "{STANDING_ORDERS_PATH}" + "}"
    (tmp_path / "AGENTS.md").write_text(f"- Standing orders live at: {slot}\n")
    assert infer_standing_orders_path(tmp_path).source == "default"  # an unfilled slot is no value
    (tmp_path / "AGENTS.md").write_text("# x\n\n- Standing orders live at: `ops/orders.md`\n")
    v = infer_standing_orders_path(tmp_path)
    assert v.value == "ops/orders.md" and "from AGENTS.md" in v.source
    assert "standing_orders_path" not in infer(tmp_path)  # adopt's record is unchanged
