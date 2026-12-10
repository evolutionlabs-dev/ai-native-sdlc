# SPDX-License-Identifier: MIT
"""python3 -m sdlc digest: what landed, with "Needs you" at the top."""
from __future__ import annotations

import subprocess

import pytest

from conftest import GIT_ENV, git, make_repo, run_module
from sdlc.digest import digest, matches
from sdlc.render import load_overlay


def commit(repo, author, message, files):
    for rel, text in files.items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    env = {**GIT_ENV, "GIT_AUTHOR_NAME": author, "GIT_AUTHOR_EMAIL": f"{author.lower()}@example.com"}
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True, env=env)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", message], check=True, env=env)
    return git(repo, "rev-parse", "--short", "HEAD").strip()


@pytest.fixture
def landed(tmp_path):
    repo = make_repo(tmp_path / "shop", {"README.md": "# shop\n"}, remote=None)
    base = git(repo, "rev-parse", "HEAD").strip()
    commit(repo, "Ada", "Add the cart page", {"web/cart.py": "x = 1\n"})
    commit(repo, "Ada", "Charge the card on checkout\n\nStop-Class: money\n", {"web/checkout.py": "y = 1\n"})
    commit(repo, "Lin", "Fix a typo", {"docs/guide.md": "hello\n"})
    commit(repo, "Lin", "Add the refunds migration", {"db/migrations/0002_refunds.sql": "-- sql\n"})
    return repo, base


def test_flags_stop_class_trailers_and_groups_the_rest_by_author(landed):
    repo, base = landed
    cp = run_module("sdlc", "digest", str(repo), "--since", base, cwd=repo)
    assert cp.returncode == 1, cp.stdout + cp.stderr
    out = cp.stdout
    needs, green = out.index("Needs you (1)"), out.index("Landed on green (3 commit(s), 2 author(s))")
    assert needs < green
    assert "Charge the card on checkout  (Ada)" in out[needs:green] and "Stop-Class: money" in out[needs:green]
    assert "  Lin (2)" in out[green:] and "  Ada (1)" in out[green:]
    assert "Add the cart page" in out[green:]
    assert "digest: breach: 1 commit(s) need you" in out
    assert "unmeasured" in out


def test_stop_paths_from_the_overlay_and_from_the_flag(landed):
    repo, base = landed
    (repo / ".sdlc").mkdir()
    (repo / ".sdlc/overlay.yaml").write_text('version: 1\nstop_paths:\n  - "**/migrations/**"\n')
    d = digest(repo, since=base)
    assert d["state"] == "breach"
    assert sorted(c.subject for c in d["flagged"]) == ["Add the refunds migration", "Charge the card on checkout"]
    assert d["stop_paths_source"] == "from .sdlc/overlay.yaml"
    cp = run_module("sdlc", "digest", str(repo), "--since", base, "--stop-paths", "docs/*.md", cwd=repo)
    assert "touches docs/guide.md (stop path docs/*.md)" in cp.stdout
    assert "Add the refunds migration" in cp.stdout.split("Landed on green")[1]  # the flag replaces the overlay


def test_nothing_flagged_is_clear(landed):
    repo, _ = landed
    since = git(repo, "rev-parse", "HEAD~2").strip()  # after the money commit
    cp = run_module("sdlc", "digest", str(repo), "--since", since, cwd=repo)
    assert cp.returncode == 0, cp.stdout
    assert "Needs you (0)" in cp.stdout and "Landed on green (2 commit(s), 1 author(s))" in cp.stdout
    assert "digest: clear" in cp.stdout


def test_default_window_is_the_last_24_hours(landed):
    repo, _ = landed
    d = digest(repo)
    assert d["since"] == "in the last 24 hours" and len(d["commits"]) == 5  # init plus four


def test_bad_ref_no_git_and_bad_overlay_are_cannot_measure(landed, tmp_path):
    repo, _ = landed
    cp = run_module("sdlc", "digest", str(repo), "--since", "no-such-ref", cwd=repo)
    assert cp.returncode == 2 and "cannot-measure" in cp.stdout and "no-such-ref" in cp.stdout
    plain = tmp_path / "plain"
    plain.mkdir()
    cp = run_module("sdlc", "digest", str(plain), cwd=plain)
    assert cp.returncode == 2 and "not a git repository" in cp.stdout
    (repo / ".sdlc").mkdir()
    (repo / ".sdlc/overlay.yaml").write_text("stop_paths: 3\n")
    assert digest(repo)["state"] == "cannot-measure"


def test_globs():
    assert matches("db/migrations/1.sql", "**/migrations/**")
    assert matches("migrations/1.sql", "**/migrations/**")
    assert matches("billing/a/b.py", "billing/")
    assert matches("src/deep/secrets.env", "*.env")  # no slash: any file name
    assert not matches("docs/a/b.md", "docs/*.md")
    assert matches("docs/b.md", "docs/*.md")


def test_listed_in_help_and_the_overlay_accepts_stop_paths(tmp_path):
    cp = run_module("sdlc", "--help", cwd=tmp_path)
    assert cp.returncode == 0 and "digest" in cp.stdout
    assert load_overlay('version: 1\nstop_paths:\n  - "billing/**"\n')["rules"] == []
