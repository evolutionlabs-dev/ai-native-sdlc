# SPDX-License-Identifier: MIT
"""Round 4: stop classes are mechanical. The pre-push hook blocks a commit in
a stop class with no Approved-by: trailer; the installer writes the starter
.sdlc/stop-paths, copies the digest, upgrades its own hook and prints
CODEOWNERS lines. Every hook test pushes to a real bare remote."""
from __future__ import annotations

import shutil
import subprocess
import sys

import pytest

import install
from conftest import FIXTURES, GIT_ENV, KIT, git, make_repo, run_module

TEST_CMD = "true"
# The starter's active globs (decision 56).
STARTER_GLOBS = ("AGENTS.md", "CLAUDE.md", ".claude/commands/*", ".github/workflows/*", "*migrations/*", ".env*")


def push(repo, *args, approved=None):
    env = {k: v for k, v in GIT_ENV.items() if k != "SDLC_APPROVED"}
    if approved is not None:
        env["SDLC_APPROVED"] = approved
    return subprocess.run(["git", "-C", str(repo), "push", "-q", "origin", *(args or ("main",))],
                          capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL)


def commit(repo, message, files):
    for rel, text in files.items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "--short", "HEAD").strip()


@pytest.fixture
def app(tmp_path):
    """A repository with the kit's hook, billing/* as a stop path, and main already on its bare remote."""
    repo = make_repo(tmp_path / "app", {"README.md": "# app\n", ".sdlc/stop-paths": "# money\nbilling/*\n"},
                     remote=None)
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, env=GIT_ENV)
    git(repo, "remote", "add", "origin", str(bare))
    code, msg = install.write_hook(repo, TEST_CMD)
    assert code == 0, msg
    first = push(repo)  # the first commit adds .sdlc/stop-paths: a gate change
    assert first.returncode != 0 and "gate change (changes .sdlc/stop-paths)" in first.stderr
    first = push(repo, approved="Dana")
    assert first.returncode == 0, first.stderr
    return repo


# ------------------------------------------------------------- the hook

def test_a_stop_class_commit_blocks_until_it_carries_approved_by(app):
    sha = commit(app, "Charge the card on checkout\n\nStop-Class: money\n", {"web/checkout.py": "x = 1\n"})
    p = push(app)
    assert p.returncode != 0
    err = p.stderr
    assert "pre-push: needs you:" in err
    assert f"{sha} Charge the card on checkout  (Stop-Class: money)" in err
    assert "For the person who owns this repository: approve with one of these," in err
    assert "Approved-by: <your name>" in err and "SDLC_APPROVED='<your name>' git push" in err
    assert "(an agent must never approve its own stop-class commit; the digest flags one that does)" in err
    assert ("This stops mistakes, not a determined agent: back it with CODEOWNERS and branch protection "
            "(docs/ai-native-sdlc/getting-started.md).") in err
    assert "running:" not in err  # the cheap check runs first and stops the push before the tests
    git(app, "commit", "-q", "--amend", "-m",
        "Charge the card on checkout\n\nStop-Class: money\nApproved-by: Dana\n")
    p = push(app)
    assert p.returncode == 0, p.stderr
    assert "1 commit(s) approved by an Approved-by: trailer" in p.stderr
    assert "clear: the tests passed" in p.stderr and "on the tip only" in p.stderr


def test_sdlc_approved_lets_one_push_through(app):
    commit(app, "Rotate the key\n\nStop-Class: secrets\n", {"conf/key.txt": "k\n"})
    assert push(app).returncode != 0
    p = push(app, approved="dana")
    assert p.returncode == 0, p.stderr
    assert "1 commit(s) approved for this push by SDLC_APPROVED=dana" in p.stderr


def test_an_empty_sdlc_approved_is_not_an_approval(app):
    commit(app, "Refund\n\nStop-Class: money\n", {"web/refund.py": "r\n"})
    p = push(app, approved="")
    assert p.returncode != 0 and "needs you" in p.stderr


def test_a_stop_path_match_blocks_and_star_crosses_folders(app):
    commit(app, "Add the cart page", {"web/cart.py": "x = 1\n"})
    assert push(app).returncode == 0  # outside the stop paths: tests only
    sha = commit(app, "Tidy invoices", {"billing/invoices/render.py": "y = 1\n"})
    p = push(app)
    assert p.returncode != 0
    assert f"{sha} Tidy invoices  (touches billing/invoices/render.py (stop path billing/*))" in p.stderr


def test_a_commit_already_on_the_remote_is_not_scanned_again(app):
    commit(app, "Change prices\n\nStop-Class: money\n", {"web/prices.py": "p\n"})
    assert push(app, approved="dana").returncode == 0
    commit(app, "Fix a typo", {"README.md": "# app, fixed\n"})
    p = push(app)
    assert p.returncode == 0, p.stderr
    assert "approved" not in p.stderr  # remote..local held only the typo


def test_a_new_branch_scans_only_commits_no_remote_has(app):
    commit(app, "Change prices\n\nStop-Class: money\n", {"web/prices.py": "p\n"})
    assert push(app, approved="dana").returncode == 0
    git(app, "checkout", "-q", "-b", "feature")
    commit(app, "Plain work", {"web/a.py": "a\n"})
    p = push(app, "feature")
    assert p.returncode == 0, p.stderr  # main's unapproved-by-trailer commit is on origin/main: not rescanned
    sha = commit(app, "Edit billing", {"billing/x.py": "b\n"})
    p = push(app, "feature")
    assert p.returncode != 0
    assert f"{sha} Edit billing" in p.stderr and "Change prices" not in p.stderr


def test_deleting_a_branch_is_not_scanned(app):
    git(app, "checkout", "-q", "-b", "gone")
    commit(app, "Edit billing\n\nApproved-by: Dana\n", {"billing/x.py": "b\n"})
    assert push(app, "gone").returncode == 0
    git(app, "checkout", "-q", "main")
    p = push(app, "--delete", "gone")
    assert p.returncode == 0, p.stderr


def test_no_stop_paths_file_still_reads_trailers(app):
    (app / ".sdlc/stop-paths").unlink()
    git(app, "commit", "-q", "-am", "drop the stop paths")
    assert push(app).returncode != 0  # a gate change needs a person
    assert push(app, approved="Dana").returncode == 0
    commit(app, "Edit billing", {"billing/x.py": "b\n"})
    assert push(app).returncode == 0  # no globs: a path alone needs no one
    commit(app, "Send the newsletter\n\nStop-Class: customer-facing\n", {"mail/n.txt": "n\n"})
    p = push(app)
    assert p.returncode != 0 and "Stop-Class: customer-facing" in p.stderr


def test_the_hook_parses_in_every_posix_shell_present(tmp_path):
    hook = tmp_path / "pre-push"
    hook.write_text(install.hook_script("make test"))
    shells = [s for s in (["sh"], ["dash"], ["bash", "--posix"], ["ksh"]) if shutil.which(s[0])]
    assert shells
    for sh in shells:
        cp = subprocess.run([*sh, "-n", str(hook)], capture_output=True, text=True)
        assert cp.returncode == 0, (sh, cp.stderr)


# ------------------------------------------------------------- upgrading the hook

def _hook(repo):
    return repo / ".git/hooks/pre-push"


def test_a_foreign_hook_is_refused_and_left_alone(tmp_path):
    repo = make_repo(tmp_path / "r", {"a.txt": "a\n"}, remote=None)
    _hook(repo).write_text("#!/bin/sh\necho mine\n")
    code, msg = install.write_hook(repo, TEST_CMD)
    assert code == 1 and "the kit did not write it" in msg
    assert _hook(repo).read_text() == "#!/bin/sh\necho mine\n"


def test_an_older_kit_hook_is_upgraded_keeping_its_test_command(tmp_path):
    repo = make_repo(tmp_path / "r", {"a.txt": "a\n"}, remote=None)
    old = (FIXTURES / "pre-push-3.0-round3.sh").read_text().replace("@TEST_CMD@", "'make test'")
    assert install.HOOK_MARKER not in old  # the round 3 hook had no marker: matched by its bytes
    _hook(repo).write_text(old)
    code, msg = install.write_hook(repo, None)
    assert code == 0 and "upgraded" in msg, msg
    new = _hook(repo).read_text()
    assert install.HOOK_MARKER in new.splitlines() and "TEST_CMD='make test'" in new
    assert "needs you" in new
    code, msg = install.write_hook(repo, None)
    assert code == 0 and "unchanged" in msg


def test_a_marked_hook_is_upgraded_and_an_unmarked_edit_is_refused(tmp_path):
    repo = make_repo(tmp_path / "r", {"a.txt": "a\n"}, remote=None)
    marked = install.hook_script("pytest -q") + "# a local note\n"
    _hook(repo).write_text(marked)
    code, msg = install.write_hook(repo, "ignored", explicit=False)
    assert code == 0 and "upgraded" in msg
    assert _hook(repo).read_text() == install.hook_script("pytest -q")  # the note goes; TEST_CMD stays
    code, _ = install.write_hook(repo, "make check", explicit=True)
    assert code == 0 and "TEST_CMD='make check'" in _hook(repo).read_text()
    edited = (FIXTURES / "pre-push-3.0-round3.sh").read_text().replace("@TEST_CMD@", "'x'") + "echo mine\n"
    _hook(repo).write_text(edited)
    code, msg = install.write_hook(repo, "make check")
    assert code == 1 and _hook(repo).read_text() == edited


def test_install_sh_hook_upgrades_through_the_cli(tmp_path):
    repo = make_repo(tmp_path / "r", {"a.txt": "a\n"}, remote=None)
    _hook(repo).write_text((FIXTURES / "pre-push-3.0-round3.sh").read_text().replace("@TEST_CMD@", "'true'"))
    cp = subprocess.run(["bash", str(KIT / "install.sh"), str(repo), "--hook", "--no-infer"],
                        capture_output=True, text=True, env=GIT_ENV)
    assert cp.returncode == 0, cp.stdout + cp.stderr
    assert "hook: upgraded" in cp.stdout and install.HOOK_MARKER in _hook(repo).read_text()


# ------------------------------------------------------------- the starter and the digest copy

def fake_kit(tmp_path, digest_text=None):
    kit = tmp_path / "kit"
    (kit / "templates").mkdir(parents=True)
    (kit / "docs").mkdir()
    shutil.copy(KIT / "install.py", kit)
    (kit / "templates/AGENTS.md").write_text("# Brief\n")
    (kit / "docs/getting-started.md").write_text("# Start\n")
    if digest_text is not None:
        (kit / "sdlc").mkdir()
        (kit / "sdlc/digest.py").write_text(digest_text)
    return kit


def run_install(kit, *args):
    return subprocess.run([sys.executable, str(kit / "install.py"), *map(str, args)], capture_output=True,
                          text=True, env=GIT_ENV)


def test_core_install_writes_the_stop_paths_starter_once_and_never_overwrites_it(tmp_path):
    kit, target = fake_kit(tmp_path), tmp_path / "repo"
    target.mkdir()
    cp = run_install(kit, target)
    assert cp.returncode == 0 and "wrote      .sdlc/stop-paths" in cp.stdout
    text = (target / ".sdlc/stop-paths").read_text()
    for example in ("# billing/*", "# docs/public/*"):  # the examples stay commented out
        assert example in text.splitlines()
    assert "hook" in text and "digest" in text
    assert install.active_globs(text) == list(STARTER_GLOBS)  # decision 56: active defaults
    lines = text.splitlines()
    first = lines.index("AGENTS.md")
    assert lines[first - 2:first] == [
        "# On by default: the brief and routines (the human's), CI, schema changes",
        "# and secrets. Harmless when a path is absent; delete any you do not want."]
    assert all(len(line) <= 78 for line in lines)
    assert "unchanged  .sdlc/stop-paths" in run_install(kit, target).stdout
    (target / ".sdlc/stop-paths").write_text("billing/*\n")
    cp = run_install(kit, target, "--force")
    assert "yours      .sdlc/stop-paths" in cp.stdout
    assert (target / ".sdlc/stop-paths").read_text() == "billing/*\n"


def test_an_adopted_repository_with_force_keeps_its_sdlc_folder(tmp_path):
    kit, target = fake_kit(tmp_path), tmp_path / "repo"
    (target / ".sdlc").mkdir(parents=True)
    (target / ".sdlc/edition.json").write_text("{}")
    assert run_install(kit, target).returncode == 1  # refused on edition.json alone
    assert not (target / ".sdlc/stop-paths").exists()
    assert run_install(kit, target, "--force").returncode == 0
    assert (target / ".sdlc/stop-paths").exists() and (target / ".sdlc/edition.json").read_text() == "{}"


def test_the_digest_copy_is_written_updated_kept_and_forced(tmp_path):
    v1 = "#!/usr/bin/env python3\nprint('digest v1')\n"
    kit, target = fake_kit(tmp_path, v1), tmp_path / "repo"
    target.mkdir()
    dest = target / ".sdlc/digest.py"
    assert "wrote      .sdlc/digest.py" in run_install(kit, target).stdout
    lines = dest.read_text().splitlines()
    assert lines[0] == "#!/usr/bin/env python3" and lines[1].startswith("# ai-native-sdlc-kit copy sha256=")
    assert install.untouched_copy(dest.read_bytes())
    assert "unchanged  .sdlc/digest.py" in run_install(kit, target).stdout
    (kit / "sdlc/digest.py").write_text(v1.replace("v1", "v2"))  # a newer kit
    cp = run_install(kit, target)
    assert "updated    .sdlc/digest.py" in cp.stdout and "digest v2" in dest.read_text()
    dest.write_text(dest.read_text() + "# my change\n")  # now it is yours
    (kit / "sdlc/digest.py").write_text(v1.replace("v1", "v3"))
    cp = run_install(kit, target)
    assert "kept       .sdlc/digest.py" in cp.stdout and "my change" in dest.read_text()
    cp = run_install(kit, target, "--force")
    assert "wrote      .sdlc/digest.py" in cp.stdout and "digest v3" in dest.read_text()


def test_a_kit_without_sdlc_says_the_digest_was_not_installed(tmp_path):
    kit, target = fake_kit(tmp_path), tmp_path / "repo"
    target.mkdir()
    cp = run_install(kit, target)
    assert cp.returncode == 0 and "note       .sdlc/digest.py not installed" in cp.stdout


def test_the_real_kit_installs_a_digest_that_runs(py_repo):
    cp = subprocess.run([sys.executable, str(KIT / "install.py"), str(py_repo), "--no-infer"],
                        capture_output=True, text=True, env=GIT_ENV)
    assert cp.returncode == 0, cp.stdout + cp.stderr
    run = subprocess.run([sys.executable, "-I", ".sdlc/digest.py"], capture_output=True, text=True,
                         env=GIT_ENV, cwd=py_repo)
    # py_repo's first commit adds .github/workflows/ci.yml: a starter stop path (decision 56).
    assert run.returncode == 1, run.stdout + run.stderr
    assert "Needs you (1)" in run.stdout
    assert "touches .github/workflows/ci.yml (stop path .github/workflows/*)" in run.stdout


# ------------------------------------------------------------- CODEOWNERS

def test_codeowners_prints_a_line_per_active_glob_and_writes_nothing(tmp_path):
    target = tmp_path / "repo"
    (target / ".sdlc").mkdir(parents=True)
    (target / ".sdlc/stop-paths").write_text(
        "# comment\nbilling/*\nmigrations/\n.github/workflows/*\n*.env\nMakefile\nsrc/*/secrets/*\n")
    before = sorted(p.relative_to(target) for p in target.rglob("*"))
    cp = run_install(KIT, target, "--codeowners", "@dana")
    assert cp.returncode == 0, cp.stdout + cp.stderr
    lines = cp.stdout.splitlines()
    for want in ("/billing/ @dana", "/migrations/ @dana", "/.github/workflows/ @dana", "*.env @dana",
                 "/Makefile @dana", "/src/*/secrets/* @dana"):
        assert want in lines, want
    assert "# src/*/secrets/*: check by hand: in CODEOWNERS * stops at /" in lines
    assert "Printed, not written" in cp.stdout
    assert sorted(p.relative_to(target) for p in target.rglob("*")) == before


def test_codeowners_with_no_active_globs_or_no_file_says_so(tmp_path):
    target = tmp_path / "repo"
    (target / ".sdlc").mkdir(parents=True)
    (target / ".sdlc/stop-paths").write_text("# billing/*\n\n# docs/public/*\n")
    cp = run_install(KIT, target, "--codeowners", "@dana")
    assert cp.returncode == 0 and "no active globs" in cp.stdout and "@dana" not in cp.stdout
    (target / ".sdlc/stop-paths").unlink()
    cp = run_install(KIT, target, "--codeowners", "@dana")
    assert cp.returncode == 2 and "cannot-measure" in cp.stdout


# ------------------------------------------------------------- small fixes (decision 39)

def test_build_dist_check_outside_a_clone_is_cannot_measure(tmp_path):
    root = tmp_path / "unzipped"
    (root / "scripts").mkdir(parents=True)
    shutil.copy(KIT / "scripts/build_dist.py", root / "scripts")
    shutil.copy(KIT / "VERSION", root)
    cp = subprocess.run([sys.executable, str(root / "scripts/build_dist.py"), "--check", "--root", str(root)],
                        capture_output=True, text=True, env=GIT_ENV)
    assert cp.returncode == 2, cp.stdout + cp.stderr
    assert "cannot-measure: clone only (the release is built from git ls-files" in cp.stdout


def test_doctor_and_gate_skip_the_adopt_checks_on_a_prose_install(py_repo):
    (py_repo / "AGENTS.md").write_text("# widget\n")
    cp = run_module("sdlc", "doctor", str(py_repo), cwd=py_repo)
    for check in ("edition", "boot_size", "rule_anchors", "ratchet"):
        line = next(ln for ln in cp.stdout.splitlines() if ln.split()[1:2] == [check])
        assert line.startswith("skipped") and "prose install (these read the adopt path's records)" in line
    assert cp.returncode == 0, cp.stdout  # proposed and tests were counted, and both are clear
    g = run_module("sdlc", "gate", str(py_repo), cwd=py_repo)
    assert g.returncode == 0 and "gate: clear" in g.stdout, g.stdout


def test_a_prose_install_with_nothing_to_count_is_still_cannot_measure(bare_repo):
    (bare_repo / "AGENTS.md").write_text("# notes\n")
    g = run_module("sdlc", "gate", str(bare_repo), cwd=bare_repo)
    assert g.returncode == 2 and "skipped         edition" in g.stdout, g.stdout


# ------------------------------------------------------------- round 9: the starter's active defaults

def test_codeowners_prints_a_line_for_each_starter_glob(tmp_path):
    target = tmp_path / "repo"
    (target / ".sdlc").mkdir(parents=True)
    (target / ".sdlc/stop-paths").write_text(install.STOP_PATHS_STARTER)
    cp = run_install(KIT, target, "--codeowners", "@dana")
    assert cp.returncode == 0, cp.stdout + cp.stderr
    owned = [l for l in cp.stdout.splitlines() if l.endswith(" @dana")]
    assert owned == ["/AGENTS.md @dana", "/CLAUDE.md @dana", "/.claude/commands/ @dana",
                     "/.github/workflows/ @dana", "*migrations/ @dana", "/.env* @dana"]
    assert "6 stop path(s)" in cp.stdout and "check by hand" not in cp.stdout
    assert "billing" not in cp.stdout and "docs/public" not in cp.stdout  # still commented out


@pytest.mark.parametrize("path,glob", [
    ("AGENTS.md", "AGENTS.md"), ("agents.md", "AGENTS.md"), ("CLAUDE.md", "CLAUDE.md"),
    (".claude/commands/lane.md", ".claude/commands/*"), (".github/workflows/ci.yml", ".github/workflows/*"),
    ("migrations/0001.sql", "*migrations/*"), ("db/migrations/0001.sql", "*migrations/*"),
    ("app/schema_migrations/x/y.rb", "*migrations/*"), (".env", ".env*"), (".env.production", ".env*"),
    ("docs/AGENTS.md", None), ("src/CLAUDE.md.bak", None), ("migrations.md", None), ("config/.env", None),
    ("README.md", None), (".claude/settings.json", None),
])
def test_the_digest_and_pr_gate_match_the_starter_globs(path, glob):
    from sdlc import digest
    globs = install.active_globs(install.STOP_PATHS_STARTER)
    assert next((g for g in globs if digest.matches(path, g)), None) == glob


def _hook_repo(tmp_path):
    """A repository on a bare remote with the kit's hook and the starter stop paths, approved on main."""
    repo = make_repo(tmp_path / "app", {"README.md": "# app\n"}, remote=None)
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, env=GIT_ENV)
    git(repo, "remote", "add", "origin", str(bare))
    cp = run_install(KIT, repo, "--no-infer", "--hook", "--test-command", TEST_CMD)
    assert cp.returncode == 0, cp.stdout + cp.stderr
    assert "wrote      .sdlc/stop-paths" in cp.stdout
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "Install the kit")
    first = push(repo)  # touches AGENTS.md, CLAUDE.md, .claude/commands/* and the gate's own files
    assert first.returncode != 0
    # The hook names the first stop path it meets; the install commit was already a gate change.
    assert "Install the kit  (gate change (changes .sdlc/digest.py, .sdlc/stop-paths); touches " in first.stderr
    assert push(repo, approved="Dana").returncode == 0  # the first-push story is unchanged: one approval
    return repo


@pytest.mark.parametrize("path,glob", [
    ("AGENTS.md", "AGENTS.md"), ("db/migrations/0002_add.sql", "*migrations/*"), ("migrations/1.sql",
     "*migrations/*"), (".env.local", ".env*"), (".claude/commands/lane.md", ".claude/commands/*"),
])
def test_the_hook_blocks_a_starter_stop_path(tmp_path, path, glob):
    repo = _hook_repo(tmp_path)
    sha = commit(repo, f"Change {path}", {path: "changed\n"})
    p = push(repo)
    assert p.returncode != 0 and f"{sha} Change {path}  (touches {path} (stop path {glob}))" in p.stderr, p.stderr


def test_the_hook_lets_a_nested_agents_md_and_ordinary_code_through(tmp_path):
    repo = _hook_repo(tmp_path)
    commit(repo, "Nested brief and code", {"docs/AGENTS.md": "x\n", "src/app.py": "x = 1\n",
                                           "migrations.md": "notes\n", "config/.env": "A=1\n"})
    p = push(repo)
    assert p.returncode == 0, p.stderr
