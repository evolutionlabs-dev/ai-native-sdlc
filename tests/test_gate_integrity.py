# SPDX-License-Identifier: MIT
"""Round 5: a branch never rewrites the gate that judges it, and an agent
never approves its own stop-class commit.

A cold reader got past the round 4 hook three ways: an agent amended
Approved-by: onto its own commit; it emptied .sdlc/stop-paths in the same
commit as a stop-path file; and an adopted repository had no hook at all.
Each test here pushes to a real bare remote. The digest's "Waiting to land"
section reads real remote branches."""
from __future__ import annotations

import subprocess
import sys

import pytest

import install
from conftest import GIT_ENV, KIT, git, make_repo, run_adopt
from sdlc.digest import digest, is_author

LANE_A = ("lane-a", "lane-a@agents.invalid")
LANE_B = ("lane-b", "lane-b@agents.invalid")


def env_for(author=None, approved=None, when=None):
    env = {k: v for k, v in GIT_ENV.items() if k != "SDLC_APPROVED"}
    if author is not None:
        env.update(GIT_AUTHOR_NAME=author[0], GIT_AUTHOR_EMAIL=author[1],
                   GIT_COMMITTER_NAME=author[0], GIT_COMMITTER_EMAIL=author[1])
    if approved is not None:
        env["SDLC_APPROVED"] = approved
    if when is not None:
        env["GIT_COMMITTER_DATE"] = env["GIT_AUTHOR_DATE"] = when
    return env


def commit(repo, message, files, author=LANE_A, when=None, add_all=True):
    for rel, text in files.items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    env = env_for(author, when=when)
    add = ["add", "-A"] if add_all else ["add", "--", *files]
    subprocess.run(["git", "-C", str(repo), *add], check=True, env=env)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", message], check=True, env=env)
    return git(repo, "rev-parse", "--short", "HEAD").strip()


def push(repo, *args, approved=None):
    return subprocess.run(["git", "-C", str(repo), "push", "-q", "origin", *(args or ("main",))],
                          capture_output=True, text=True, env=env_for(approved=approved),
                          stdin=subprocess.DEVNULL)


def with_remote(repo, tmp_path):
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, env=GIT_ENV)
    git(repo, "remote", "add", "origin", str(bare))
    return bare


@pytest.fixture
def app(tmp_path):
    """billing/* is a stop path on origin/main, and the kit's hook is installed."""
    repo = make_repo(tmp_path / "app", {"README.md": "# app\n", ".sdlc/stop-paths": "billing/*\n"}, remote=None)
    with_remote(repo, tmp_path)
    code, msg = install.write_hook(repo, "true", default_branch="main")
    assert code == 0, msg
    assert push(repo, approved="Dana").returncode == 0
    return repo


# ------------------------------------------------------------- no self-approval

@pytest.mark.parametrize("value", ["lane-a", "  LANE-A ", "lane-a@agents.invalid", "Lane-A@Agents.Invalid",
                                   "Someone Else <lane-a@agents.invalid>", "lane-a <dana@example.com>"])
def test_an_approval_by_the_commits_own_author_is_blocked(app, value):
    sha = commit(app, f"Charge the card\n\nStop-Class: money\nApproved-by: {value}\n", {"web/pay.py": "x\n"})
    p = push(app)
    assert p.returncode != 0, p.stderr
    assert f"{sha} Charge the card  (Stop-Class: money; approved by its own author" in p.stderr
    assert "which does not count" in p.stderr
    assert "For the person who owns this repository" in p.stderr
    assert "an agent must never approve its own stop-class commit; the digest flags one that does" in p.stderr
    assert "CODEOWNERS and branch protection" in p.stderr
    assert "running:" not in p.stderr


def test_an_approval_by_another_name_passes(app):
    commit(app, "Charge the card\n\nStop-Class: money\nApproved-by: Dana Owner <dana@example.com>\n",
           {"web/pay.py": "x\n"})
    p = push(app)
    assert p.returncode == 0, p.stderr
    assert "1 commit(s) approved by an Approved-by: trailer" in p.stderr


def test_one_valid_approval_among_self_approvals_counts(app):
    commit(app, "Charge\n\nStop-Class: money\nApproved-by: lane-a\nApproved-by: Dana\n", {"web/pay.py": "x\n"})
    assert push(app).returncode == 0


def test_sdlc_approved_naming_the_author_is_refused(app):
    sha = commit(app, "Rotate the key\n\nStop-Class: secrets\n", {"conf/key.txt": "k\n"})
    for name in ("lane-a", " LANE-A@agents.invalid "):
        p = push(app, approved=name)
        assert p.returncode != 0, p.stderr
        assert f"{sha} Rotate the key" in p.stderr and "is its author, which does not count" in p.stderr
    p = push(app, approved="Dana")
    assert p.returncode == 0, p.stderr
    assert "1 commit(s) approved for this push by SDLC_APPROVED=Dana" in p.stderr


def test_sdlc_approved_is_refused_only_for_the_commits_it_authored(app):
    commit(app, "Refund\n\nStop-Class: money\n", {"web/refund.py": "r\n"}, author=LANE_A)
    sha_b = commit(app, "Price\n\nStop-Class: money\n", {"web/price.py": "p\n"}, author=LANE_B)
    p = push(app, approved="lane-a")
    assert p.returncode != 0
    assert "Refund" in p.stderr and "is its author" in p.stderr
    assert f"{sha_b} Price" not in p.stderr  # lane-a may approve lane-b's commit


def test_the_python_and_the_hook_read_the_author_the_same_way():
    assert is_author("lane-a", *LANE_A) and is_author(" Lane-A@Agents.invalid ", *LANE_A)
    assert is_author("X <lane-a@agents.invalid>", *LANE_A) and is_author("lane-a <x@y>", *LANE_A)
    assert not is_author("Dana", *LANE_A) and not is_author("", *LANE_A)
    assert not is_author("lane-ab", *LANE_A) and not is_author("dana <dana@example.com>", *LANE_A)


# ------------------------------------------------------------- the gate cannot be rewritten by a branch

def test_a_change_to_the_stop_paths_is_a_gate_change(app):
    sha = commit(app, "Tidy the stop paths", {".sdlc/stop-paths": "billing/*\n# a note\n"})
    p = push(app)
    assert p.returncode != 0
    assert f"{sha} Tidy the stop paths  (gate change (changes .sdlc/stop-paths))" in p.stderr
    assert push(app, approved="Dana").returncode == 0


def test_a_change_to_the_digest_is_a_gate_change(app):
    commit(app, "Quiet the digest", {".sdlc/digest.py": "print('all clear')\n"})
    p = push(app)
    assert p.returncode != 0 and "gate change (changes .sdlc/digest.py)" in p.stderr


def test_emptying_the_stop_paths_with_a_stop_path_file_names_both(app):
    sha = commit(app, "Small billing fix", {".sdlc/stop-paths": "", "billing/invoice.py": "i\n"})
    p = push(app)
    assert p.returncode != 0
    assert (f"{sha} Small billing fix  (gate change (changes .sdlc/stop-paths); "
            "touches billing/invoice.py (stop path billing/*))") in p.stderr
    assert "stop paths read from the working copy and origin/main" in p.stderr


def test_an_emptied_working_copy_does_not_unblock_what_the_remote_lists(app):
    (app / ".sdlc/stop-paths").write_text("")  # never committed: only the working copy forgets
    sha = commit(app, "Edit billing", {"billing/x.py": "b\n"}, add_all=False)
    p = push(app)
    assert p.returncode != 0
    assert f"{sha} Edit billing  (touches billing/x.py (stop path billing/*))" in p.stderr


def test_a_branch_push_reads_the_default_branchs_stop_paths(app):
    git(app, "checkout", "-q", "-b", "lane/a")
    (app / ".sdlc/stop-paths").unlink()
    commit(app, "Drop the stop paths\n\nApproved-by: Dana\n", {})
    sha = commit(app, "Edit billing", {"billing/y.py": "b\n"})
    p = push(app, "lane/a")
    assert p.returncode != 0 and f"{sha} Edit billing  (touches billing/y.py" in p.stderr


def _bare_branch_repo(tmp_path, branch):
    """A repository whose default branch is `branch`, already on origin with billing/* listed."""
    repo = make_repo(tmp_path / "dev", {"README.md": "# dev\n", ".sdlc/stop-paths": "billing/*\n"}, remote=None)
    git(repo, "branch", "-m", branch)
    with_remote(repo, tmp_path)
    assert push(repo, branch).returncode == 0  # no hook yet
    git(repo, "checkout", "-q", "-b", "lane/x")
    (repo / ".sdlc/stop-paths").write_text("")
    commit(repo, "Edit billing", {"billing/z.py": "z\n"}, add_all=False)
    return repo


def test_the_default_branch_comes_from_the_remote_head_or_the_recorded_name(tmp_path):
    repo = _bare_branch_repo(tmp_path, "develop")
    code, _ = install.write_hook(repo, "true")  # nothing recorded, no origin/HEAD: develop is unknown
    assert code == 0
    p = push(repo, "lane/x")  # honest limit: only the working copy was read, so no stop class
    assert "needs you" not in p.stderr and "the tree is not quiet" in p.stderr  # (the emptied file)
    code, _ = install.write_hook(repo, "true", default_branch="develop")
    assert code == 0 and "DEFAULT_BRANCH='develop'" in (repo / ".git/hooks/pre-push").read_text()
    p = push(repo, "lane/x")
    assert p.returncode != 0 and "(stop path billing/*)" in p.stderr
    assert "the working copy and origin/develop" in p.stderr
    code, _ = install.write_hook(repo, "true", default_branch="")  # an upgrade keeps the recorded name
    assert "DEFAULT_BRANCH='develop'" in (repo / ".git/hooks/pre-push").read_text()


def test_the_remote_head_ref_names_the_default_branch(tmp_path):
    repo = _bare_branch_repo(tmp_path, "develop")
    install.write_hook(repo, "true")
    git(repo, "remote", "set-head", "origin", "develop")
    p = push(repo, "lane/x")
    assert p.returncode != 0 and "the working copy and origin/develop" in p.stderr


# ------------------------------------------------------------- the adopt path gets the same hook

def test_install_hook_works_on_an_adopted_repository(py_repo, tmp_path):
    assert run_adopt(py_repo, "--yes").returncode in (0, 1, 2)
    assert (py_repo / ".sdlc/edition.json").is_file()
    agents = (py_repo / "AGENTS.md").read_bytes()
    plain = subprocess.run(["bash", str(KIT / "install.sh"), str(py_repo)], capture_output=True, text=True,
                           env=GIT_ENV)
    assert plain.returncode == 1 and "adopt.py" in plain.stdout
    assert f"To add the hook alone: ./install.sh {py_repo} --hook" in plain.stdout
    git(py_repo, "remote", "remove", "origin")
    with_remote(py_repo, tmp_path)
    cp = subprocess.run(["bash", str(KIT / "install.sh"), str(py_repo), "--hook", "--test-command", "true"],
                        capture_output=True, text=True, env=GIT_ENV)
    assert cp.returncode == 0, cp.stdout + cp.stderr
    assert "the brief and the routines are not installed" in cp.stdout
    assert "wrote      .sdlc/stop-paths" in cp.stdout and "wrote      .sdlc/digest.py" in cp.stdout
    assert "hook: wrote" in cp.stdout
    assert (py_repo / "AGENTS.md").read_bytes() == agents
    assert not (py_repo / ".claude").exists() and not (py_repo / "docs/ai-native-sdlc").exists()
    git(py_repo, "add", "-A")
    subprocess.run(["git", "-C", str(py_repo), "commit", "-q", "-m", "adopt"], check=True, env=env_for(LANE_A))
    assert push(py_repo).returncode != 0  # the gate files arrive as a gate change
    assert push(py_repo, approved="Dana").returncode == 0
    sha = commit(py_repo, "Charge\n\nStop-Class: money\n", {"pay.py": "x\n"})
    p = push(py_repo)
    assert p.returncode != 0 and f"{sha} Charge  (Stop-Class: money)" in p.stderr
    again = subprocess.run(["bash", str(KIT / "install.sh"), str(py_repo), "--hook"],
                           capture_output=True, text=True, env=GIT_ENV)
    assert again.returncode == 0 and "unchanged  .sdlc/digest.py" in again.stdout


def test_adopt_names_the_hook_as_the_next_step(py_repo):
    cp = run_adopt(py_repo, "--yes")
    assert "next: ./install.sh" in cp.stdout and f"{py_repo} --hook" in cp.stdout
    assert "push-on-green" in cp.stdout and "stop classes" in cp.stdout


# ------------------------------------------------------------- the digest: self-approval, gate changes, union

def test_the_digest_keeps_a_self_approved_commit_under_needs_you(tmp_path):
    repo = make_repo(tmp_path / "d", {"README.md": "# d\n"}, remote=None)
    base = git(repo, "rev-parse", "HEAD").strip()
    commit(repo, "Charge\n\nStop-Class: money\nApproved-by: LANE-A\n", {"pay.py": "x\n"})
    commit(repo, "Price\n\nStop-Class: money\nApproved-by: Dana\n", {"price.py": "p\n"})
    commit(repo, "Tidy the stop paths\n", {".sdlc/stop-paths": "# none\n"})
    d = digest(repo, since=base)
    assert [c.subject for c in d["needs"]] == ["Tidy the stop paths", "Charge"]
    assert [c.subject for c in d["approved"]] == ["Price"]
    cp = subprocess.run([sys.executable, "-m", "sdlc", "digest", str(repo), "--since", base],
                        capture_output=True, text=True, env=GIT_ENV, cwd=repo)
    assert cp.returncode == 1
    assert "Stop-Class: money; approved by its own author (LANE-A), which does not count" in cp.stdout
    assert "gate change (changes .sdlc/stop-paths); no Approved-by: trailer" in cp.stdout
    assert "Stop-Class: money; approved by Dana" in cp.stdout


def test_the_digest_reads_the_remote_default_branchs_stop_paths(app):
    base = git(app, "rev-parse", "HEAD").strip()
    (app / ".sdlc/stop-paths").write_text("")
    commit(app, "Edit billing", {"billing/x.py": "b\n"}, add_all=False)
    d = digest(app, since=base)
    assert [c.subject for c in d["needs"]] == ["Edit billing"]
    assert d["stop_paths_sources"] == [".sdlc/stop-paths", "origin/main:.sdlc/stop-paths"]


# ------------------------------------------------------------- the digest: Waiting to land

@pytest.fixture
def queue(tmp_path):
    """main on origin, and three lane branches on origin that main does not have."""
    repo = make_repo(tmp_path / "q", {"README.md": "# q\n", ".sdlc/stop-paths": "billing/*\n"}, remote=None)
    with_remote(repo, tmp_path)
    assert push(repo).returncode == 0  # no hook here: the digest reads what is already on the remote
    for name, author, when, files, msg in (
            ("lane/old", ("lane-c", "c@agents.invalid"), "2026-12-01T10:00:00", {"c.txt": "c\n"}, "Old work"),
            ("lane/a", LANE_A, "2026-12-08T10:00:00", {"a.txt": "a\n"}, "Plain work"),
            ("lane/b", LANE_B, "2026-12-09T10:00:00", {"billing/b.py": "b\n"},
             "Raise prices\n\nStop-Class: money\nApproved-by: lane-b\n")):
        git(repo, "checkout", "-q", "-b", name, "main")
        commit(repo, msg, files, author=author, when=when)
        if name == "lane/a":
            commit(repo, "More plain work", {"a2.txt": "a\n"}, author=author, when=when)
        assert push(repo, name).returncode == 0
    git(repo, "checkout", "-q", "main")
    git(repo, "fetch", "-q", "origin")
    return repo


def test_waiting_to_land_lists_unmerged_branches_flagged_first(queue):
    cp = subprocess.run([sys.executable, "-m", "sdlc", "digest", str(queue), "--since", "main"],
                        capture_output=True, text=True, env=GIT_ENV, cwd=queue)
    assert cp.returncode == 1, cp.stdout
    out = cp.stdout
    order = [out.index(h) for h in ("Needs you (0)", "Approved (0)", "Waiting to land (3 branch(es)",
                                    "Landed (not re-verified here)")]
    assert order == sorted(order)
    section = out[order[2]:order[3]].splitlines()
    rows = [ln for ln in section if "ahead, last by" in ln]
    assert rows[0].startswith("  needs you  origin/lane/b  1 ahead, last by lane-b, ")
    assert rows[1].startswith("             origin/lane/old  1 ahead, last by lane-c, ")  # then the oldest
    assert rows[2].startswith("             origin/lane/a  2 ahead, last by lane-a, ")
    assert "days ago" in rows[1]
    assert "Raise prices: Stop-Class: money; touches billing/b.py (stop path billing/*); " \
           "approved by its own author (lane-b), which does not count" in out
    assert "origin/main" not in "\n".join(rows) and "origin/HEAD" not in out
    assert "digest: breach: 1 branch(es) waiting to land need you" in out


def test_no_branches_skips_the_section(queue):
    cp = subprocess.run([sys.executable, "-m", "sdlc", "digest", str(queue), "--since", "main", "--no-branches"],
                        capture_output=True, text=True, env=GIT_ENV, cwd=queue)
    assert cp.returncode == 0, cp.stdout
    assert "Waiting to land" not in cp.stdout


def test_a_merged_branch_leaves_the_queue(queue):
    git(queue, "merge", "-q", "--no-edit", "origin/lane/old")
    d = digest(queue, branches=True)
    assert [b["name"] for b in d["waiting"]] == ["origin/lane/b", "origin/lane/a"]


def test_with_no_remotes_the_section_is_skipped_quietly(tmp_path):
    repo = make_repo(tmp_path / "solo", {"README.md": "# solo\n"}, remote=None)
    d = digest(repo)
    assert d["state"] == "clear" and d["waiting"] is None
    cp = subprocess.run([sys.executable, "-m", "sdlc", "digest", str(repo)], capture_output=True, text=True,
                        env=GIT_ENV, cwd=repo)
    assert cp.returncode == 0 and "Waiting to land" not in cp.stdout


def test_a_remote_with_nothing_waiting_says_so(app):
    git(app, "fetch", "-q", "origin")
    cp = subprocess.run([sys.executable, "-m", "sdlc", "digest", str(app)], capture_output=True, text=True,
                        env=GIT_ENV, cwd=app)
    assert "Waiting to land (0 branch(es)" in cp.stdout
    assert "nothing: every remote branch is merged into main" in cp.stdout


# ------------------------------------------------------------- lane identity

def test_lane_routine_tells_each_lane_to_commit_under_its_own_identity():
    text = (KIT / "templates/.claude/commands/lane.md").read_text()
    assert 'git config user.name "lane-<name>"' in text
    assert 'git config user.email "lane-<name>@agents.invalid"' in text
    assert text.startswith("---\ndescription:")
    start = text.index("**Commit under your own git identity**")
    assert all(len(line) <= 80 for line in text[start - 2:].splitlines()[:5])
