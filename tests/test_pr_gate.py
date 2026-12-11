# SPDX-License-Identifier: MIT
"""Round 8: the server-side gate for pull requests, case-insensitive stop
paths, and the digest's open pull requests.

pr_gate runs on real repositories with fixture review JSON, as a script (the
way the workflow runs it), never against a live host. gh is replaced by a
fake script on PATH, or removed from PATH."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import install
from conftest import GIT_ENV, KIT, git, make_repo
from sdlc import digest as D
from sdlc import pr_gate as G
from test_stop_classes import app, commit as hook_commit, push  # noqa: F401  (app is a fixture)

PR_GATE = KIT / "sdlc" / "pr_gate.py"
HOST_VARS = ("GITHUB_STEP_SUMMARY", "GITHUB_EVENT_PATH", "GITHUB_REPOSITORY", "SDLC_APPROVED")


def bin_dir(tmp_path: Path, gh_script: str | None = None) -> Path:
    """A PATH folder holding git (linked) and, if given, a fake gh."""
    d = tmp_path / "bin"
    d.mkdir(exist_ok=True)
    for tool in ("git", "sh", "cat"):
        found = shutil.which(tool)
        if found and not (d / tool).exists():
            (d / tool).symlink_to(found)
    if gh_script is not None:
        gh = d / "gh"
        gh.write_text("#!/bin/sh\n" + gh_script)
        gh.chmod(0o755)
    return d


def host_env(path_dir: Path | None = None, **extra: str) -> dict:
    env = {k: v for k, v in GIT_ENV.items() if k not in HOST_VARS}
    if path_dir is not None:
        env["PATH"] = str(path_dir)
    env.update(extra)
    return env


def author_commit(repo: Path, author: str, message: str, files: dict, email: str | None = None) -> str:
    for rel, text in files.items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    env = {**GIT_ENV, "GIT_AUTHOR_NAME": author,
           "GIT_AUTHOR_EMAIL": email or f"{author.lower()}@example.com"}
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True, env=env)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "--allow-empty", "-m", message], check=True, env=env)
    return git(repo, "rev-parse", "HEAD").strip()


@pytest.fixture
def pr(tmp_path):
    """main holds billing/* as a stop path; the branch 'feature' is the pull request."""
    repo = make_repo(tmp_path / "shop", {"README.md": "# shop\n", ".sdlc/stop-paths": "# money\nbilling/*\n"},
                     remote=None)
    base = git(repo, "rev-parse", "HEAD").strip()
    git(repo, "checkout", "-q", "-b", "feature")
    return repo, base


def gate(repo, base, head, *args, reviews=None, tmp=None, env=None, author="lane-a"):
    cmd = [sys.executable, str(PR_GATE), str(repo), "--base", base, "--head", head]
    if reviews is not None:
        f = Path(tmp) / "reviews.json"
        f.write_text(json.dumps(reviews))
        cmd += ["--reviews-json", str(f)]
    if author:
        cmd += ["--pr-author", author]
    return subprocess.run(cmd + list(args), capture_output=True, text=True, env=env or host_env(),
                          stdin=subprocess.DEVNULL)


def approved(login, state="APPROVED", **more):
    return {"user": {"login": login}, "state": state, **more}


# ------------------------------------------------------------- the five verdicts

def test_no_stop_class_is_clear_without_gh(pr, tmp_path):
    repo, base = pr
    head = author_commit(repo, "lane-a", "Add the cart page", {"web/cart.py": "x = 1\n"})
    cp = gate(repo, base, head, env=host_env(bin_dir(tmp_path)))  # no gh, no reviews: not needed
    assert cp.returncode == 0, cp.stdout + cp.stderr
    assert "## Stop classes: clear" in cp.stdout and "No commit in this pull request is in a stop class" in cp.stdout
    assert cp.stdout.rstrip().endswith("pr_gate: clear: no stop-class commit in 1 commit(s)")


def test_a_stop_class_with_no_reviews_is_a_breach(pr, tmp_path):
    repo, base = pr
    head = author_commit(repo, "lane-a", "Charge the card\n\nStop-Class: money\n", {"web/pay.py": "p\n"})
    cp = gate(repo, base, head, reviews=[], tmp=tmp_path)
    assert cp.returncode == 1, cp.stdout
    assert ("needs you: 1 stop-class commit(s); approve the pull request as a person who wrote none of them"
            in cp.stdout)
    assert "| Stop-Class: money |" in cp.stdout and "- none yet" in cp.stdout


def test_approved_by_the_pr_author_only_is_a_breach(pr, tmp_path):
    repo, base = pr
    head = author_commit(repo, "lane-a", "Edit billing", {"billing/x.py": "b\n"})
    event = tmp_path / "event.json"
    event.write_text(json.dumps({"pull_request": {"number": 7, "user": {"login": "Lane-A"},
                                                  "base": {"sha": base}, "head": {"sha": head}}}))
    f = tmp_path / "reviews.json"
    f.write_text(json.dumps([approved("lane-a")]))
    cp = subprocess.run([sys.executable, str(PR_GATE), str(repo), "--event", str(event), "--reviews-json", str(f)],
                        capture_output=True, text=True, env=host_env())
    assert cp.returncode == 1, cp.stdout
    assert "- lane-a: APPROVED (does not count: is the pull request's author)" in cp.stdout
    assert "pull request author: Lane-A" in cp.stdout


def test_approved_by_a_stop_class_commits_author_is_a_breach(pr, tmp_path):
    repo, base = pr
    author_commit(repo, "Ada", "Raise the limit\n\nStop-Class: money\n", {"web/limit.py": "l\n"})
    head = author_commit(repo, "Bot", "Tidy invoices", {"billing/inv.py": "i\n"},
                         email="4242+dana-gh@users.noreply.github.com")
    for reviewer, why in (("ada", "wrote stop-class commit"), ("dana-gh", "wrote stop-class commit")):
        cp = gate(repo, base, head, reviews=[approved(reviewer)], tmp=tmp_path)
        assert cp.returncode == 1, cp.stdout
        assert f"- {reviewer}: APPROVED (does not count: {why}" in cp.stdout
        assert "needs you: 2 stop-class commit(s)" in cp.stdout


def test_approved_by_a_third_person_is_clear(pr, tmp_path):
    repo, base = pr
    head = author_commit(repo, "lane-a", "Charge the card\n\nStop-Class: money\n", {"web/pay.py": "p\n"})
    cp = gate(repo, base, head, reviews=[approved("lane-a"), approved("dana", commit_id=head)], tmp=tmp_path)
    assert cp.returncode == 0, cp.stdout
    assert "- dana: APPROVED (counts)" in cp.stdout
    assert "pr_gate: clear: 1 stop-class commit(s), approved by dana, who wrote none of them" in cp.stdout


def test_the_latest_review_wins_and_a_comment_does_not_change_it(pr, tmp_path):
    repo, base = pr
    head = author_commit(repo, "lane-a", "Charge the card\n\nStop-Class: money\n", {"web/pay.py": "p\n"})
    later = [approved("dana", submitted_at="2026-12-10T01:00:00Z"),
             approved("Dana", "CHANGES_REQUESTED", submitted_at="2026-12-10T02:00:00Z")]
    cp = gate(repo, base, head, reviews=later, tmp=tmp_path)
    assert cp.returncode == 1, cp.stdout
    assert "Dana: CHANGES_REQUESTED (does not count: latest review is CHANGES_REQUESTED)" in cp.stdout
    reordered = [later[1], later[0]]  # submitted_at decides, not the order of the list
    assert gate(repo, base, head, reviews=reordered, tmp=tmp_path).returncode == 1
    commented = [approved("dana"), approved("dana", "COMMENTED")]
    assert gate(repo, base, head, reviews=commented, tmp=tmp_path).returncode == 0
    dismissed = [approved("dana"), approved("dana", "DISMISSED")]
    assert gate(repo, base, head, reviews=dismissed, tmp=tmp_path).returncode == 1


def test_an_approval_of_an_earlier_head_is_stale(pr, tmp_path):
    repo, base = pr
    first = author_commit(repo, "lane-a", "Plain work", {"web/a.py": "a\n"})
    head = author_commit(repo, "lane-a", "Then billing", {"billing/x.py": "b\n"})
    cp = gate(repo, base, head, reviews=[approved("dana", commit_id=first)], tmp=tmp_path)
    assert cp.returncode == 1, cp.stdout
    assert f"approved an earlier head ({first[:7]}); a commit came after the review" in cp.stdout


def test_an_approved_by_trailer_does_not_count_on_the_server(pr, tmp_path):
    repo, base = pr
    head = author_commit(repo, "lane-a", "Edit billing\n\nApproved-by: Dana\n", {"billing/x.py": "b\n"})
    cp = gate(repo, base, head, reviews=[], tmp=tmp_path)
    assert cp.returncode == 1, cp.stdout
    assert "An `Approved-by:` trailer does not count here" in cp.stdout


# ------------------------------------------------------------- the gate the branch cannot rewrite

def test_a_head_that_empties_stop_paths_is_still_flagged_by_the_base_and_as_a_gate_change(pr, tmp_path):
    repo, base = pr
    head = author_commit(repo, "lane-a", "Quietly edit billing",
                         {".sdlc/stop-paths": "# nothing here\n", "billing/x.py": "b\n"})
    cp = gate(repo, base, head, reviews=[], tmp=tmp_path)
    assert cp.returncode == 1, cp.stdout
    assert "gate change (changes .sdlc/stop-paths)" in cp.stdout
    assert "touches billing/x.py (stop path billing/*)" in cp.stdout
    assert "head:.sdlc/stop-paths, base:.sdlc/stop-paths" in cp.stdout


@pytest.mark.parametrize("rel", [".sdlc/pr_gate.py", ".github/workflows/sdlc-gate.yml", ".sdlc/digest.py"])
def test_a_change_to_the_gate_itself_is_a_stop_class(pr, tmp_path, rel):
    repo, base = pr
    head = author_commit(repo, "lane-a", "Loosen the gate", {rel: "pass\n"})
    cp = gate(repo, base, head, reviews=[], tmp=tmp_path)
    assert cp.returncode == 1 and f"gate change (changes {rel})" in cp.stdout, cp.stdout


def test_stop_paths_match_in_any_case(pr, tmp_path):
    repo, base = pr
    head = author_commit(repo, "lane-a", "Edit Billing", {"Billing/x.py": "b\n"})
    cp = gate(repo, base, head, reviews=[], tmp=tmp_path)
    assert cp.returncode == 1 and "touches Billing/x.py (stop path billing/*)" in cp.stdout, cp.stdout


# ------------------------------------------------------------- cannot-measure

def test_gh_missing_is_cannot_measure(pr, tmp_path):
    repo, base = pr
    head = author_commit(repo, "lane-a", "Edit billing", {"billing/x.py": "b\n"})
    cp = gate(repo, base, head, "--repo", "example/shop", "--pr", "3", env=host_env(bin_dir(tmp_path)))
    assert cp.returncode == 2, cp.stdout
    assert "## Stop classes: cannot-measure" in cp.stdout and "gh is not on PATH" in cp.stdout
    assert "cannot-measure is never clear" in cp.stdout


def test_a_failing_api_is_cannot_measure(pr, tmp_path):
    repo, base = pr
    head = author_commit(repo, "lane-a", "Edit billing", {"billing/x.py": "b\n"})
    path = bin_dir(tmp_path, "echo 'HTTP 401: Bad credentials' >&2\nexit 1\n")
    cp = gate(repo, base, head, "--repo", "example/shop", "--pr", "3", env=host_env(path))
    assert cp.returncode == 2 and "HTTP 401: Bad credentials" in cp.stdout, cp.stdout


def test_a_base_not_in_history_is_cannot_measure(pr, tmp_path):
    repo, _ = pr
    head = author_commit(repo, "lane-a", "Work", {"web/a.py": "a\n"})
    cp = gate(repo, "0123456789abcdef0123456789abcdef01234567", head, reviews=[], tmp=tmp_path)
    assert cp.returncode == 2 and "is not in this clone's history" in cp.stdout and "fetch-depth: 0" in cp.stdout


def test_unknown_pr_author_with_a_stop_class_is_cannot_measure(pr, tmp_path):
    repo, base = pr
    head = author_commit(repo, "lane-a", "Edit billing", {"billing/x.py": "b\n"})
    cp = gate(repo, base, head, reviews=[approved("dana")], tmp=tmp_path, author=None)
    assert cp.returncode == 2 and "author is unknown" in cp.stdout, cp.stdout


# ------------------------------------------------------------- gh, as on the host

FAKE_GH = """\
case "$*" in
  *pulls/9/reviews*) cat "$FAKE/reviews.json" ;;
  *pulls/9/commits*) cat "$FAKE/commits.json" ;;
  *pulls/9*) cat "$FAKE/pull.json" ;;
  *) echo "unexpected: $*" >&2; exit 1 ;;
esac
"""


def test_reads_reviews_author_and_commit_logins_through_gh(pr, tmp_path):
    repo, base = pr
    head = author_commit(repo, "Lane Bot", "Edit billing", {"billing/x.py": "b\n"}, email="bot@example.com")
    fake = tmp_path / "fake"
    fake.mkdir()
    (fake / "pull.json").write_text(json.dumps({"number": 9, "user": {"login": "opener"}}))
    (fake / "commits.json").write_text(json.dumps([{"sha": head, "author": {"login": "robin"}}]))
    # two pages, printed back to back, as gh api --paginate does
    (fake / "reviews.json").write_text(json.dumps([approved("robin", commit_id=head)]) + json.dumps([]))
    env = host_env(bin_dir(tmp_path, FAKE_GH), FAKE=str(fake), GITHUB_REPOSITORY="example/shop")
    run = [sys.executable, str(PR_GATE), str(repo), "--base", base, "--head", head, "--pr", "9"]
    cp = subprocess.run(run, capture_output=True, text=True, env=env)
    assert cp.returncode == 1, cp.stdout + cp.stderr  # robin is the commit's GitHub login
    assert "- robin: APPROVED (does not count: wrote stop-class commit" in cp.stdout
    assert "pull request author: opener" in cp.stdout
    (fake / "reviews.json").write_text(json.dumps([approved("robin"), approved("dana", commit_id=head)]))
    cp = subprocess.run(run, capture_output=True, text=True, env=env)
    assert cp.returncode == 0, cp.stdout + cp.stderr
    assert "from gh api repos/example/shop/pulls/9/reviews" in cp.stdout


# ------------------------------------------------------------- the summary

def test_the_step_summary_is_written_and_matches_stdout(pr, tmp_path):
    repo, base = pr
    head = author_commit(repo, "lane-a", "Edit billing", {"billing/x.py": "b | c\n"})
    summary = tmp_path / "summary.md"
    summary.write_text("earlier step\n")
    cp = gate(repo, base, head, reviews=[], tmp=tmp_path, env=host_env(GITHUB_STEP_SUMMARY=str(summary)))
    assert cp.returncode == 1
    text = summary.read_text()
    assert text.startswith("earlier step\n")  # appended, never overwritten
    assert text[len("earlier step\n"):] == cp.stdout
    assert "## Stop classes: breach" in text and "| Commit | Author | Why |" in text


# ------------------------------------------------------------- one classification, three readers

def test_the_hook_the_digest_and_pr_gate_flag_the_same_commits(app, tmp_path):
    base = git(app, "rev-parse", "HEAD").strip()
    git(app, "checkout", "-q", "-b", "mixed")
    plain = hook_commit(app, "Plain work", {"web/a.py": "a\n"})
    upper = hook_commit(app, "Upper-case billing", {"Billing/Inv.py": "i\n"})
    trailer = hook_commit(app, "Refund\n\nStop-Class: money\n", {"web/refund.py": "r\n"})
    workflow = hook_commit(app, "Touch the gate", {".github/workflows/sdlc-gate.yml": "on: push\n"})
    approved_ok = hook_commit(app, "Approved billing\n\nApproved-by: Dana\n", {"billing/ok.py": "o\n"})
    head = git(app, "rev-parse", "HEAD").strip()

    p = push(app, "mixed")
    assert p.returncode != 0
    by_hook = set(re.findall(r"pre-push:   ([0-9a-f]{7,}) ", p.stderr))

    commits = D.read_commits(app, [f"{base}..{head}"])
    globs, _ = D.stop_paths(app, None, "main")
    D.classify(commits, globs)
    by_digest = {c.short for c in commits if c.needs_you}

    classified = G.classify_range(app, base, head)
    by_gate = {c.short for c in classified["flagged"]}

    assert by_hook == by_digest == {upper, trailer, workflow}
    assert by_gate == {upper, trailer, workflow, approved_ok}  # on the server a trailer is no approval
    assert plain not in by_gate
    reasons = {c.short: D._why(c) for c in classified["flagged"]}
    assert reasons[upper] == "touches Billing/Inv.py (stop path billing/*)"
    assert reasons[workflow] == "gate change (changes .github/workflows/sdlc-gate.yml)"


# ------------------------------------------------------------- the hook: Billing/ is billing/

def test_the_hook_blocks_a_stop_path_in_another_case(app):
    sha = hook_commit(app, "Edit Billing", {"Billing/x.py": "b\n"})
    p = push(app)
    assert p.returncode != 0
    assert f"{sha} Edit Billing  (touches Billing/x.py (stop path billing/*))" in p.stderr
    assert "matched in any case" in p.stderr
    assert push(app, approved="Dana").returncode == 0


def test_the_hook_reads_an_upper_case_glob_too(app):
    (app / ".sdlc/stop-paths").write_text("MIGRATIONS/*\n")
    git(app, "commit", "-q", "-am", "stop paths in capitals")
    assert push(app, approved="Dana").returncode == 0  # a gate change, approved
    sha = hook_commit(app, "Add a migration", {"migrations/1.sql": "--\n"})
    p = push(app)
    assert p.returncode != 0 and f"{sha} Add a migration  (touches migrations/1.sql (stop path MIGRATIONS/*))" \
        in p.stderr


# ------------------------------------------------------------- install --ci

def run_install(target, *args, env=None):
    return subprocess.run([sys.executable, str(KIT / "install.py"), str(target), *args], capture_output=True,
                          text=True, env=env or GIT_ENV, stdin=subprocess.DEVNULL)


def test_install_ci_writes_the_workflow_and_the_gate(py_repo):
    cp = run_install(py_repo, "--ci")
    assert cp.returncode == 0, cp.stdout + cp.stderr
    for rel in (".github/workflows/sdlc-gate.yml", ".sdlc/pr_gate.py", ".sdlc/digest.py", ".sdlc/stop-paths"):
        assert f"wrote      {rel}" in cp.stdout, rel
    assert "In branch protection, require the checks 'tests' and 'stop-classes'" in cp.stdout
    wf = (py_repo / ".github/workflows/sdlc-gate.yml").read_text()
    assert not install.PLACEHOLDER_RE.search(wf)  # no unfilled kit placeholder
    assert "{{TEST_CMD}}" not in wf
    for expr in ("${{ github.event.pull_request.base.sha }}", "${{ github.event.pull_request.head.sha }}",
                 "${{ github.event.pull_request.number }}", "${{ github.token }}"):
        assert expr in wf, expr  # GitHub's expressions kept exactly
    assert install.workflow_test_command(wf) and "pytest" in install.workflow_test_command(wf)
    assert install.untouched_copy(wf.encode())
    header = (KIT / "templates/ci/sdlc-gate.yml").read_text().splitlines()[:3]
    assert wf.splitlines()[:3] == header and wf.splitlines()[3].startswith("# ai-native-sdlc-kit copy sha256=")
    again = run_install(py_repo, "--ci")
    assert "unchanged  .github/workflows/sdlc-gate.yml" in again.stdout
    assert "unchanged  .sdlc/pr_gate.py" in again.stdout


def test_the_installed_workflow_parses_as_yaml(py_repo):
    yaml = pytest.importorskip("yaml")
    assert run_install(py_repo, "--ci", "--set", "TEST_CMD=make test: all").returncode == 0
    doc = yaml.safe_load((py_repo / ".github/workflows/sdlc-gate.yml").read_text())
    on = doc.get("on", doc.get(True))  # YAML 1.1 reads the key `on` as true
    assert on["pull_request"]["types"] == ["opened", "synchronize", "reopened"]
    assert on["pull_request_review"]["types"] == ["submitted", "dismissed"]
    assert doc["permissions"] == {"contents": "read", "pull-requests": "read"}
    assert set(doc["jobs"]) == {"tests", "stop-classes"}
    assert doc["jobs"]["tests"]["env"]["TEST_CMD"] == "make test: all"  # a colon is safe in the block
    steps = doc["jobs"]["stop-classes"]["steps"]
    assert steps[0]["with"]["fetch-depth"] == 0
    assert steps[-1]["env"]["GH_TOKEN"] == "${{ github.token }}"
    assert steps[-1]["run"].startswith("python3 .sdlc/pr_gate.py --base ${{ github.event.pull_request.base.sha }}")


def test_the_workflow_template_holds_one_kit_placeholder_and_only_github_expressions_else():
    text = (KIT / "templates/ci/sdlc-gate.yml").read_text()
    assert install.PLACEHOLDER_RE.findall(text) == ["TEST_CMD"]
    assert len(text.splitlines()[0:3]) == 3 and all(ln.startswith("# ") for ln in text.splitlines()[:3])
    assert "required checks" in text.splitlines()[1] and "cannot approve its own" in text.splitlines()[2]
    assert install.fill("${{ github.token }} ${{TEST_CMD}} {{TEST_CMD}}", {"TEST_CMD": "make"}) == \
        "${{ github.token }} ${{TEST_CMD}} make"


def test_an_edited_workflow_is_kept_unless_force_and_an_unedited_one_keeps_its_command(py_repo):
    assert run_install(py_repo, "--ci", "--set", "TEST_CMD=make check").returncode == 0
    wf = py_repo / ".github/workflows/sdlc-gate.yml"
    cp = run_install(py_repo, "--ci", "--no-infer")  # no command now: the installed one is kept
    assert cp.returncode == 0 and "unchanged  .github/workflows/sdlc-gate.yml" in cp.stdout, cp.stdout
    wf.write_text(wf.read_text() + "# mine\n")
    cp = run_install(py_repo, "--ci", "--set", "TEST_CMD=make check")
    assert "kept       .github/workflows/sdlc-gate.yml" in cp.stdout and "# mine" in wf.read_text()
    assert "--force" in cp.stdout
    cp = run_install(py_repo, "--ci", "--set", "TEST_CMD=make check", "--force")
    assert "wrote      .github/workflows/sdlc-gate.yml" in cp.stdout and "# mine" not in wf.read_text()


def test_ci_with_no_test_command_refuses_the_workflow(bare_repo):
    cp = run_install(bare_repo, "--ci", "--no-infer")
    assert cp.returncode == 1, cp.stdout
    assert "ci refused: no test command is known" in cp.stdout
    assert not (bare_repo / ".github/workflows/sdlc-gate.yml").exists()
    assert (bare_repo / ".sdlc/pr_gate.py").exists()


def test_ci_works_on_an_adopted_repository_and_with_the_hook(tmp_path):
    repo = make_repo(tmp_path / "adopted", {"README.md": "# a\n", ".sdlc/edition.json": "{}"}, remote=None)
    cp = run_install(repo, "--ci", "--hook", "--test-command", "true")
    assert cp.returncode == 0, cp.stdout + cp.stderr
    assert "--hook adds the pre-push hook; --ci adds .github/workflows/sdlc-gate.yml" in cp.stdout
    assert not (repo / "AGENTS.md").exists()
    assert (repo / ".git/hooks/pre-push").exists() and (repo / ".github/workflows/sdlc-gate.yml").exists()
    assert "In branch protection, require the checks 'tests' and 'stop-classes'" in cp.stdout


def test_the_installed_gate_runs_with_no_kit_and_needs_the_digest_beside_it(py_repo, tmp_path):
    assert run_install(py_repo, "--ci", "--no-infer", "--set", "TEST_CMD=true").returncode == 0
    git(py_repo, "add", "-A")
    git(py_repo, "commit", "-q", "-m", "install the gate")
    base = git(py_repo, "rev-parse", "HEAD~1").strip()
    head = git(py_repo, "rev-parse", "HEAD").strip()
    env = {k: v for k, v in host_env().items() if k != "PYTHONPATH"}
    reviews = tmp_path / "r.json"
    reviews.write_text(json.dumps([approved("dana", commit_id=head)]))
    run = [sys.executable, "-I", ".sdlc/pr_gate.py", "--base", base, "--head", head, "--pr-author", "t",
           "--reviews-json", str(reviews)]
    cp = subprocess.run(run, capture_output=True, text=True, env=env, cwd=py_repo)
    assert cp.returncode == 0, cp.stdout + cp.stderr  # installing the gate is a gate change; dana approved it
    assert "gate change (changes " in cp.stdout and ".sdlc/pr_gate.py" in cp.stdout
    assert not (py_repo / ".sdlc/__pycache__").exists()
    (py_repo / ".sdlc/digest.py").unlink()
    cp = subprocess.run(run, capture_output=True, text=True, env=env, cwd=py_repo)
    assert cp.returncode == 2 and "digest.py is not beside pr_gate.py" in cp.stdout


# ------------------------------------------------------------- kit_check ignores GitHub expressions

def test_kit_check_counts_kit_placeholders_and_never_github_expressions(tmp_path):
    sys.path.insert(0, str(KIT / "scripts"))
    import kit_check
    root = tmp_path / "kit"
    (root / "templates/ci").mkdir(parents=True)
    (root / "docs").mkdir()
    (root / "docs/getting-started.md").write_text("| Placeholder | Needed by |\n|---|---|\n| `{{TEST_CMD}}` | core |\n")
    (root / "templates/ci/gate.yml").write_text(
        "run: {{TEST_CMD}}\ntoken: ${{ github.token }}\nodd: ${{SECRET_NAME}}\n")
    r = kit_check.check_placeholders(root)
    assert r.status == kit_check.CLEAR, r.details
    (root / "templates/ci/gate.yml").write_text("run: {{UNDOCUMENTED}}\n")
    r = kit_check.check_placeholders(root)
    assert r.status == kit_check.BREACH and any("UNDOCUMENTED" in d for d in r.details)


# ------------------------------------------------------------- the digest: open pull requests

@pytest.fixture
def prs_repo(tmp_path):
    repo = make_repo(tmp_path / "shop", {"README.md": "# shop\n", ".sdlc/stop-paths": "billing/*\n"})
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    git(repo, "checkout", "-q", "-b", "feature")
    author_commit(repo, "lane-a", "Edit Billing", {"Billing/x.py": "b\n"})
    git(repo, "update-ref", "refs/remotes/origin/feature", "HEAD")
    git(repo, "checkout", "-q", "-b", "typo", "main")
    author_commit(repo, "lane-b", "Fix a typo", {"README.md": "# shop!\n"})
    git(repo, "update-ref", "refs/remotes/origin/typo", "HEAD")
    git(repo, "checkout", "-q", "main")
    return repo


def digest_run(repo, *args, env):
    return subprocess.run([sys.executable, "-m", "sdlc", "digest", str(repo), "--since", "main", *args],
                          capture_output=True, text=True, env=env, cwd=repo)


def test_digest_prs_without_gh_says_not_read_and_never_fails_for_it(prs_repo, tmp_path):
    env = host_env(bin_dir(tmp_path), PYTHONPATH=str(KIT))
    plain = digest_run(prs_repo, env=env)
    cp = digest_run(prs_repo, "--prs", env=env)
    assert "Open pull requests: not read (no gh)" in cp.stdout
    assert "Open pull requests" not in plain.stdout  # opt-in: no --prs, no section, no gh call
    assert cp.returncode == plain.returncode  # the optional section never changes the state


def test_digest_prs_lists_open_pull_requests_and_flags_the_one_that_needs_you(prs_repo, tmp_path):
    rows = [{"number": 5, "title": "Edit Billing", "author": {"login": "lane-a"}, "headRefName": "feature",
             "baseRefName": "main"},
            {"number": 6, "title": "Fix a typo", "author": {"login": "lane-b"}, "headRefName": "typo",
             "baseRefName": "main"},
            {"number": 8, "title": "From a fork", "author": {"login": "guest"}, "headRefName": "patch-1",
             "baseRefName": "main"}]
    (tmp_path / "prs.json").write_text(json.dumps(rows))
    gh = 'case "$1 $2" in "pr list") cat "$FAKE/prs.json" ;; *) exit 1 ;; esac\n'
    env = host_env(bin_dir(tmp_path, gh), FAKE=str(tmp_path), PYTHONPATH=str(KIT))
    cp = digest_run(prs_repo, "--prs", env=env)
    out = cp.stdout
    assert "Open pull requests (3 open; 1 need you; from gh pr list; commits read from origin" in out
    assert "  needs you  #5  Edit Billing  (by lane-a, feature -> main), 1 commit(s)" in out
    assert "touches Billing/x.py (stop path billing/*); no Approved-by: trailer" in out
    assert "             #6  Fix a typo  (by lane-b, typo -> main), 1 commit(s)" in out
    assert "#8  From a fork  (by guest, patch-1 -> main): head origin/patch-1 not fetched here" in out
    assert out.index("#5") < out.index("#6")


def test_digest_prs_when_gh_fails_or_there_is_no_github_remote(prs_repo, tmp_path):
    env = host_env(bin_dir(tmp_path, "echo 'not logged in' >&2\nexit 4\n"), PYTHONPATH=str(KIT))
    cp = digest_run(prs_repo, "--prs", env=env)
    assert "Open pull requests: not read (gh failed: not logged in)" in cp.stdout
    git(prs_repo, "remote", "set-url", "origin", str(tmp_path / "elsewhere.git"))
    cp = digest_run(prs_repo, "--prs", env=env)
    assert "Open pull requests: not read (no GitHub remote)" in cp.stdout


def test_gate_files_are_the_same_list_in_the_digest_the_gate_and_the_hook():
    assert D.GATE_FILES == (".sdlc/stop-paths", ".sdlc/digest.py", ".sdlc/pr_gate.py",
                            ".github/workflows/sdlc-gate.yml")
    hook = install.hook_script("true")
    assert "|".join(D.GATE_FILES) in hook
    assert G._d.GATE_FILES == D.GATE_FILES
