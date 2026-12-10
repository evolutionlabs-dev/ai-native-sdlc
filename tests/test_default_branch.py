# SPDX-License-Identifier: MIT
"""Round 6: a deletion or a history rewrite of the default branch needs a
person, by content, not by label.

A cold reader ran a force push of a lane branch onto main. It rewrote main's
history and went through with "tests passed", because the hook only knew a
stop class when a commit was labelled one. Each test here pushes to a real
bare remote."""
from __future__ import annotations

import shutil
import subprocess
import sys

import pytest

import install
from conftest import GIT_ENV, git, make_repo

LANE = ("lane-rw", "lane-rw@agents.invalid")


def env_for(approved=None, author=LANE):
    env = {k: v for k, v in GIT_ENV.items() if k != "SDLC_APPROVED"}
    env.update(GIT_AUTHOR_NAME=author[0], GIT_AUTHOR_EMAIL=author[1],
               GIT_COMMITTER_NAME=author[0], GIT_COMMITTER_EMAIL=author[1])
    if approved is not None:
        env["SDLC_APPROVED"] = approved
    return env


def push(repo, *args, approved=None):
    return subprocess.run(["git", "-C", str(repo), "push", "-q", "origin", *args],
                          capture_output=True, text=True, env=env_for(approved),
                          stdin=subprocess.DEVNULL)


def commit(repo, message, files):
    for rel, text in files.items():
        (repo / rel).write_text(text)
    env = env_for()
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True, env=env)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", message], check=True, env=env)
    return git(repo, "rev-parse", "HEAD").strip()


def remote_sha(repo, branch="main"):
    out = git(repo, "ls-remote", "origin", f"refs/heads/{branch}").split()
    return out[0] if out else None


def _hook(repo):
    return repo / ".git/hooks/pre-push"


@pytest.fixture
def app(tmp_path):
    """main on a bare remote with two commits, and the kit's hook installed."""
    repo = make_repo(tmp_path / "app", {"README.md": "# app\n"}, remote=None)
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], check=True, env=GIT_ENV)
    git(repo, "remote", "add", "origin", str(bare))
    code, msg = install.write_hook(repo, "true", default_branch="main")
    assert code == 0, msg
    commit(repo, "Second", {"a.txt": "a\n"})
    p = push(repo, "main")
    assert p.returncode == 0, p.stderr
    return repo


def rewrite_main(repo):
    """A lane branch from main's parent, checked out: the reader's lane/rw."""
    git(repo, "checkout", "-q", "-b", "lane/rw", "main~1")
    return commit(repo, "Rewrite", {"b.txt": "b\n"})


# ------------------------------------------------------------- history rewrites

def test_a_force_push_to_the_default_branch_blocks(app):
    before = remote_sha(app)
    sha = rewrite_main(app)
    p = push(app, "--force", "lane/rw:main")
    assert p.returncode != 0
    err = p.stderr
    assert "pre-push: needs you: this push deletes or rewrites the history of the default branch." in err
    assert f"history rewrite of main: {sha[:7]} Rewrite does not contain the remote's main at {before[:7]}" in err
    assert "For the person who owns this repository:" in err
    assert "SDLC_APPROVED='<your name>' git push <the same arguments>" in err
    assert "A trailer cannot approve this: a deletion or a rewrite is not a commit, so no commit carries it." in err
    assert "running:" not in err  # the scan runs before the tests
    assert remote_sha(app) == before


def test_a_non_author_approves_the_rewrite(app):
    sha = rewrite_main(app)
    p = push(app, "--force", "lane/rw:main", approved="Dana")
    assert p.returncode == 0, p.stderr
    assert "default branch: history rewrite of main, approved for this push by SDLC_APPROVED=Dana." in p.stderr
    assert "clear: the tests passed" in p.stderr
    assert remote_sha(app) == sha


@pytest.mark.parametrize("name", ["lane-rw", "LANE-RW", "lane-rw@agents.invalid",
                                  "lane-rw <lane-rw@agents.invalid>"])
def test_the_author_cannot_approve_the_rewrite(app, name):
    before = remote_sha(app)
    sha = rewrite_main(app)
    p = push(app, "--force", "lane/rw:main", approved=name)
    assert p.returncode != 0
    assert f"SDLC_APPROVED={name} is the author of {sha[:7]}, which does not count" in p.stderr
    assert remote_sha(app) == before


def test_a_trailer_does_not_approve_a_rewrite(app):
    before = remote_sha(app)
    git(app, "checkout", "-q", "-b", "lane/rw", "main~1")
    commit(app, "Rewrite\n\nApproved-by: Dana\n", {"b.txt": "b\n"})
    p = push(app, "--force", "lane/rw:main")
    assert p.returncode != 0 and "history rewrite of main" in p.stderr
    assert remote_sha(app) == before


def test_a_fast_forward_to_the_default_branch_is_free(app):
    commit(app, "Third", {"c.txt": "c\n"})
    p = push(app, "main")
    assert p.returncode == 0, p.stderr
    assert "rewrite" not in p.stderr and "needs you" not in p.stderr


def test_force_pushing_a_lane_branch_is_free(app):
    git(app, "checkout", "-q", "-b", "lane/x")
    commit(app, "Lane work", {"x.txt": "1\n"})
    assert push(app, "lane/x").returncode == 0
    git(app, "reset", "-q", "--hard", "main")
    sha = commit(app, "Lane work, rebased", {"x.txt": "2\n"})
    p = push(app, "--force", "lane/x")
    assert p.returncode == 0, p.stderr
    assert "needs you" not in p.stderr
    assert remote_sha(app, "lane/x") == sha


def test_with_no_default_branch_named_main_and_master_are_guarded(tmp_path):
    repo = make_repo(tmp_path / "app", {"README.md": "# app\n"}, remote=None)
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "master", str(bare)], check=True, env=GIT_ENV)
    git(repo, "branch", "-m", "master")
    assert install.write_hook(repo, "true")[0] == 0
    commit(repo, "Second", {"a.txt": "a\n"})
    url = str(bare)  # pushing to a URL: no refs/remotes/<remote>/ to name the default branch
    env = env_for()
    assert subprocess.run(["git", "-C", str(repo), "push", "-q", url, "master"], env=env,
                          capture_output=True).returncode == 0
    git(repo, "reset", "-q", "--hard", "HEAD~1")
    commit(repo, "Rewrite", {"b.txt": "b\n"})
    p = subprocess.run(["git", "-C", str(repo), "push", "-q", "--force", url, "master"], env=env,
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert p.returncode != 0 and "history rewrite of master" in p.stderr


# ------------------------------------------------------------- deletions

def test_deleting_the_default_branch_blocks_and_any_name_approves(app, tmp_path):
    # The remote would refuse to delete its current branch; let it, so the hook is the only judge.
    git(tmp_path / "remote.git", "config", "receive.denyDeleteCurrent", "ignore")
    git(app, "checkout", "-q", "-b", "lane/keep")
    p = push(app, "--delete", "main")
    assert p.returncode != 0
    assert "pre-push:   deletes main" in p.stderr
    assert "A trailer cannot approve this" in p.stderr
    assert remote_sha(app) is not None
    p = push(app, "--delete", "main", approved="Dana")
    assert "default branch: deletes main, approved for this push by SDLC_APPROVED=Dana." in p.stderr
    assert remote_sha(app) is None, p.stderr


def test_deleting_a_lane_branch_stays_free(app):
    git(app, "checkout", "-q", "-b", "lane/gone")
    assert push(app, "lane/gone").returncode == 0
    p = push(app, "--delete", "lane/gone")
    assert p.returncode == 0, p.stderr
    assert remote_sha(app, "lane/gone") is None


# ------------------------------------------------------------- cannot-measure

def test_a_remote_sha_this_clone_lacks_is_cannot_measure(app, tmp_path):
    other = tmp_path / "other"
    subprocess.run(["git", "clone", "-q", str(tmp_path / "remote.git"), str(other)], check=True, env=GIT_ENV)
    theirs = commit(other, "Someone else's work", {"o.txt": "o\n"})
    assert subprocess.run(["git", "-C", str(other), "push", "-q", "origin", "main"], env=env_for(),
                          capture_output=True).returncode == 0
    commit(app, "Mine", {"m.txt": "m\n"})
    for approved in (None, "Dana"):  # an approval cannot stand in for a measurement
        p = push(app, "--force", "main", approved=approved)
        assert p.returncode != 0
        assert "cannot-measure: fetch first: cannot tell whether this push rewrites main." in p.stderr
        assert f"at {theirs[:7]}, a commit this clone does not have" in p.stderr
        assert remote_sha(app) == theirs


# ------------------------------------------------------------- every shell

SHELLS = [s for s in ("sh", "dash", "bash", "ksh") if shutil.which(s)]


@pytest.mark.parametrize("shell", SHELLS)
def test_the_hook_parses_and_blocks_a_rewrite_in_each_shell(app, shell):
    hook = _hook(app)
    argv = [shell, "--posix"] if shell == "bash" else [shell]
    cp = subprocess.run([*argv, "-n", str(hook)], capture_output=True, text=True)
    assert cp.returncode == 0, cp.stderr
    text = hook.read_text().replace("#!/bin/sh\n", f"#!/usr/bin/env {shell}\n", 1)
    if shell == "bash":
        text = text.replace("#!/usr/bin/env bash\n", "#!/usr/bin/env bash\nset -o posix\n", 1)
    hook.write_text(text)
    before = remote_sha(app)
    rewrite_main(app)
    p = push(app, "--force", "lane/rw:main")
    assert p.returncode != 0 and "history rewrite of main" in p.stderr, (shell, p.stderr)
    assert remote_sha(app) == before
    p = push(app, "--force", "lane/rw:main", approved="Dana")
    assert p.returncode == 0, (shell, p.stderr)


# ------------------------------------------------------------- the digest

def test_the_digest_shows_who_approved_each_waiting_commit(app):
    git(app, "checkout", "-q", "-b", "lane/price", "main")
    (app / "p.txt").write_text("p\n")
    env = env_for()
    subprocess.run(["git", "-C", str(app), "add", "-A"], check=True, env=env)
    subprocess.run(["git", "-C", str(app), "commit", "-q", "-m",
                    "Raise prices\n\nStop-Class: money\nApproved-by: Dana Example\n"], check=True, env=env)
    p = push(app, "lane/price")
    assert p.returncode == 0, p.stderr
    git(app, "checkout", "-q", "main")
    cp = subprocess.run([sys.executable, "-m", "sdlc", "digest", str(app)], capture_output=True, text=True,
                        env=GIT_ENV, cwd=app)
    out = cp.stdout
    section = out[out.index("Waiting to land"):out.index("Landed (not re-verified here)")]
    assert "origin/lane/price  1 ahead, last by lane-rw" in section
    assert ("Raise prices: Stop-Class: money; approved by Dana Example (author lane-rw)") in section
    assert cp.returncode == 0, out  # an approval by someone else does not need you


# ------------------------------------------------------------- the python note

@pytest.mark.skipif(shutil.which("python") is not None or shutil.which("python3") is None,
                    reason="needs python3 on PATH and no python")
def test_the_hook_says_when_it_used_python3(app):
    hook = _hook(app)
    hook.write_text(hook.read_text().replace("TEST_CMD='true'", "TEST_CMD='python -c pass'", 1))
    commit(app, "Third", {"c.txt": "c\n"})
    p = push(app, "main")
    assert p.returncode == 0, p.stderr
    assert "pre-push: used python3: no `python` on PATH" in p.stderr
    assert "running: python3 -c pass" in p.stderr
