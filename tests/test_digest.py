# SPDX-License-Identifier: MIT
"""The digest: what landed, with "Needs you" and "Approved" at the top.

It runs two ways: from the kit (python3 -m sdlc digest) and as the copy the
installer puts in a repository (python3 .sdlc/digest.py), which must run
with no kit on the path."""
from __future__ import annotations

import subprocess
import sys

import pytest

from conftest import GIT_ENV, KIT, git, make_repo, run_module
from sdlc.digest import digest, matches, overlay_stop_paths, percent, report, routed_line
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
    needs, approved = out.index("Needs you (1)"), out.index("Approved (0)")
    rest = out.index("Landed (not re-verified here): 3 commit(s) by 2 author(s)")
    assert needs < approved < rest
    assert "Charge the card on checkout  (Ada)" in out[needs:approved] and "Stop-Class: money" in out[needs:approved]
    assert "  Lin (2)" in out[rest:] and "  Ada (1)" in out[rest:]
    assert "Add the cart page" in out[rest:]
    assert "digest: breach: 1 commit(s) need you" in out
    # 1 of the 4 landed commits is routed to a person; no remote, so no branch count
    routed = "Routed to you: 1 of 4 commit(s) landed (25%)."
    assert routed in out and out.index(routed) > rest
    assert out.index(routed) < out.index("Review load saved: unmeasured. The routed share above is measured")
    assert "green" not in out.lower()


def test_an_approved_stop_class_is_listed_with_who_approved_it(landed):
    repo, base = landed
    commit(repo, "Ada", "Raise the refund limit\n\nStop-Class: money\nApproved-by: Dana\n",
           {"web/refund.py": "z = 1\n"})
    d = digest(repo, since=base)
    assert [c.subject for c in d["approved"]] == ["Raise the refund limit"]
    assert d["approved"][0].approved_by == ["Dana"]
    assert [c.subject for c in d["needs"]] == ["Charge the card on checkout"]
    since = git(repo, "rev-parse", "HEAD~1").strip()  # only the approved commit
    cp = run_module("sdlc", "digest", str(repo), "--since", since, cwd=repo)
    assert cp.returncode == 0, cp.stdout
    assert "Needs you (0)" in cp.stdout and "Approved (1)" in cp.stdout
    assert "Stop-Class: money; approved by Dana" in cp.stdout
    assert "digest: clear" in cp.stdout


def test_stop_paths_from_the_file_the_overlay_and_the_flag_add_up(landed):
    repo, base = landed
    (repo / ".sdlc").mkdir()
    (repo / ".sdlc/overlay.yaml").write_text('version: 1\nstop_paths:\n  - "*migrations/*"\n')
    d = digest(repo, since=base)
    assert d["state"] == "breach"
    assert sorted(c.subject for c in d["needs"]) == ["Add the refunds migration", "Charge the card on checkout"]
    assert d["stop_paths_sources"] == [".sdlc/overlay.yaml"]
    (repo / ".sdlc/stop-paths").write_text("# comment\n\nweb/cart.py\n")
    cp = run_module("sdlc", "digest", str(repo), "--since", base, "--stop-paths", "docs/*", cwd=repo)
    head = cp.stdout.split("Approved (")[0]
    assert "touches docs/guide.md (stop path docs/*)" in head  # the flag adds
    assert "Add the refunds migration" in head  # the overlay still counts
    assert "touches web/cart.py (stop path web/cart.py)" in head  # so does the file
    assert "(from .sdlc/stop-paths, .sdlc/overlay.yaml, --stop-paths)" in cp.stdout


def test_nothing_flagged_is_clear(landed):
    repo, _ = landed
    since = git(repo, "rev-parse", "HEAD~2").strip()  # after the money commit
    cp = run_module("sdlc", "digest", str(repo), "--since", since, cwd=repo)
    assert cp.returncode == 0, cp.stdout
    assert "Needs you (0)" in cp.stdout and "Landed (not re-verified here): 2 commit(s) by 1 author(s)" in cp.stdout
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


def test_a_since_ref_off_the_first_parent_chain_says_so_and_names_the_merge(tmp_path):
    repo = make_repo(tmp_path / "m", {"README.md": "# m\n"}, remote=None)
    git(repo, "checkout", "-q", "-b", "side")
    side = commit(repo, "Ada", "Side work", {"side.txt": "s\n"})
    git(repo, "checkout", "-q", "main")
    commit(repo, "Lin", "Main work", {"main.txt": "m\n"})
    git(repo, "merge", "-q", "--no-ff", "-m", "Merge side", "side")
    merge = git(repo, "rev-parse", "--short", "HEAD").strip()
    cp = run_module("sdlc", "digest", str(repo), "--since", side, cwd=repo)
    assert cp.returncode == 2, cp.stdout
    assert "not on the first-parent chain of main" in cp.stdout
    assert f"--since {merge}" in cp.stdout and "git log --first-parent" in cp.stdout
    git(repo, "branch", "elsewhere", "HEAD~1")
    git(repo, "checkout", "-q", "elsewhere")
    other = commit(repo, "Lin", "Never merged", {"x.txt": "x\n"})
    d = digest(repo, since=other, branch="main")
    assert d["state"] == "cannot-measure" and "not in the history of main" in d["reason"]


def test_globs_match_as_the_hook_does():
    assert matches("billing/x/y.py", "billing/*")  # * matches / as in a sh case pattern
    assert matches("billing/a/b.py", "billing/")  # a trailing / is the whole folder
    assert matches("billing/a/b.py", "/billing/*")  # a leading / is dropped
    assert matches("src/deep/secrets.env", "*.env")
    assert matches("docs/a/b.md", "docs/*.md")
    assert matches("db/migrations/1.sql", "*migrations/*")
    assert not matches("migrations/1.sql", "*/migrations/*")
    assert matches("Billing/x.py", "billing/*")  # any case, like the hook: one folder on macOS
    assert matches("billing/x.py", "BILLING/*") and matches("Db/Migrations/1.SQL", "*migrations/*")
    assert not matches("web/billing.py", "billing/*")


def test_the_overlay_stop_paths_are_read_without_a_yaml_library():
    assert overlay_stop_paths("version: 1\n") is None
    assert overlay_stop_paths('stop_paths:\n  - "billing/*"\n  - migrations/*  # db\nversion: 1\n') == \
        ["billing/*", "migrations/*"]
    assert overlay_stop_paths("stop_paths: ['a/*', \"b/*\"]\n") == ["a/*", "b/*"]
    assert overlay_stop_paths("stop_paths: []\n") == []
    assert overlay_stop_paths('stop_paths: "one/*"\n') == ["one/*"]
    assert overlay_stop_paths("# stop_paths:\n#   - x\nversion: 1\n") is None


def test_listed_in_help_and_the_overlay_accepts_stop_paths(tmp_path):
    cp = run_module("sdlc", "--help", cwd=tmp_path)
    assert cp.returncode == 0 and "digest" in cp.stdout
    assert load_overlay('version: 1\nstop_paths:\n  - "billing/*"\n')["rules"] == []


def test_digest_imports_nothing_from_the_kit():
    text = (KIT / "sdlc/digest.py").read_text()
    assert "from sdlc" not in text and "import sdlc" not in text and "from ." not in text


# ------------------------------------------------------------- the installed copy

@pytest.fixture
def installed(tmp_path, landed):
    """The landed repository with the kit installed, so .sdlc/digest.py is the installer's copy."""
    repo, base = landed
    cp = subprocess.run([sys.executable, str(KIT / "install.py"), str(repo), "--no-infer"],
                        capture_output=True, text=True, env=GIT_ENV)
    assert cp.returncode == 0, cp.stdout + cp.stderr
    assert (repo / ".sdlc/digest.py").is_file()
    return repo, base


def run_copy(repo, *args, cwd=None):
    """python3 -I: no PYTHONPATH, no user site, so the kit's sdlc package cannot be imported."""
    return subprocess.run([sys.executable, "-I", ".sdlc/digest.py", *args], capture_output=True, text=True,
                          env=GIT_ENV, cwd=cwd or repo, stdin=subprocess.DEVNULL)


def test_the_installed_copy_runs_from_the_target_with_no_kit(installed):
    repo, base = installed
    (repo / ".sdlc/stop-paths").write_text("db/*\n")
    commit(repo, "Ada", "Change the price table\n\nStop-Class: money\nApproved-by: Dana\n",
           {"web/prices.py": "p = 2\n"})
    probe = subprocess.run([sys.executable, "-I", "-c", "import sdlc"], capture_output=True, text=True,
                           env=GIT_ENV, cwd=repo)
    assert probe.returncode != 0  # the kit really is out of reach
    cp = run_copy(repo, "--since", base)
    assert cp.returncode == 1, cp.stdout + cp.stderr
    out = cp.stdout
    needs, approved = out.split("Approved (")[0], out.split("Approved (")[1].split("Landed (")[0]
    assert "Charge the card on checkout" in needs and "Stop-Class: money" in needs
    assert "touches db/migrations/0002_refunds.sql (stop path db/*)" in needs
    assert approved.startswith("1)") and "Change the price table" in approved and "approved by Dana" in approved
    assert "Landed (not re-verified here)" in out and "green" not in out.lower()
    assert "Routed to you: 2 of 5 commit(s) landed (40%)" in out and "Review load saved: unmeasured." in out
    assert run_copy(repo, "--help").stdout.startswith("usage: python3 .sdlc/digest.py")


def test_the_installed_copy_reports_a_since_ref_off_the_first_parent_chain(installed):
    repo, _ = installed
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "install the kit")
    git(repo, "checkout", "-q", "-b", "side")
    side = commit(repo, "Ada", "Side work", {"side.txt": "s\n"})
    git(repo, "checkout", "-q", "main")
    commit(repo, "Lin", "Main work", {"main.txt": "m\n"})
    git(repo, "merge", "-q", "--no-ff", "-m", "Merge side", "side")
    cp = run_copy(repo, "--since", side)
    assert cp.returncode == 2 and "not on the first-parent chain of main" in cp.stdout
    first_parent = git(repo, "rev-parse", "--short", "HEAD~1").strip()
    assert run_copy(repo, "--since", first_parent).returncode in (0, 1)


# ------------------------------------------------------------- round 7: the routed share


def test_percent_is_a_whole_number_or_n_a():
    assert percent(0, 0) == "n/a" and percent(3, 0) == "n/a"
    assert percent(0, 5) == "0%" and percent(5, 5) == "100%"
    assert percent(1, 3) == "33%" and percent(2, 3) == "67%" and percent(1, 8) == "13%"  # half rounds up


def test_routed_line_counts_needs_you_of_landed_and_flagged_of_waiting():
    d = {"commits": list(range(7)), "needs": [1, 2], "waiting": [{"needs": [1]}, {"needs": []}, {"needs": []}]}
    assert routed_line(d) == ("Branches waiting for you: 1 of 3 branch(es).\n"
                              "Routed to you: 2 of 7 commit(s) landed (29%).")
    d = {"commits": [], "needs": [], "waiting": []}
    assert routed_line(d) == ("Branches waiting for you: 0 of 0 branch(es).\n"
                              "Routed to you: 0 of 0 commit(s) landed (n/a).")
    d = {"commits": [], "needs": [], "waiting": None}
    assert routed_line(d).startswith("Branches waiting for you: not read") and "(n/a)." in routed_line(d)


def test_a_window_with_nothing_landed_reads_n_a(landed):
    repo, _ = landed
    head = git(repo, "rev-parse", "HEAD").strip()
    d = digest(repo, since=head)
    assert d["state"] == "clear" and d["commits"] == []
    out = report(d)
    assert "Routed to you: 0 of 0 commit(s) landed (n/a)" in out
    lines = out.splitlines()
    assert lines[-2].startswith("Review load saved: unmeasured.") and lines[-3].startswith("Routed to you:")
    assert lines[-4].startswith("Branches waiting for you:")


def test_the_digest_says_brake_is_on_first_when_the_file_exists(landed):
    repo, base = landed
    assert not report(digest(repo, since=base)).startswith("BRAKE is on")
    (repo / "BRAKE").write_text("")
    assert report(digest(repo, since=base)).splitlines()[0].startswith("BRAKE is on")


def test_the_routed_share_counts_waiting_branches(landed, tmp_path):
    repo, base = landed
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, env=GIT_ENV)
    git(repo, "remote", "add", "origin", str(bare))
    git(repo, "push", "-q", "origin", "main")
    for name, msg, files in (("lane-a", "Rotate the key\n\nStop-Class: secrets\n", {"k.txt": "k\n"}),
                             ("lane-b", "Tidy the docs", {"docs/more.md": "m\n"})):
        git(repo, "checkout", "-q", "-b", name, "main")
        commit(repo, "Ada", msg, files)
        git(repo, "push", "-q", "origin", name)
    git(repo, "checkout", "-q", "main")
    git(repo, "fetch", "-q", "origin")
    cp = run_module("sdlc", "digest", str(repo), "--since", base, cwd=repo)
    assert "Branches waiting for you: 1 of 2 branch(es).\nRouted to you: 1 of 4 commit(s) landed (25%)." in cp.stdout, cp.stdout
    cp = run_module("sdlc", "digest", str(repo), "--since", base, "--no-branches", cwd=repo)
    assert "Branches waiting for you: not read" in cp.stdout and "(25%)." in cp.stdout
