# SPDX-License-Identifier: MIT
"""The prose installer, run against a throwaway kit so the test does not
depend on which templates other parts of the kit ship today."""
from __future__ import annotations

import shutil
import subprocess
import sys

from conftest import GIT_ENV, KIT, git, make_repo

OPEN, CLOSE = "{" + "{", "}" + "}"


def ph(name: str) -> str:
    return OPEN + name + CLOSE


BEGIN, END = "<!-- sdlc:modules:begin -->", "<!-- sdlc:modules:end -->"


def fake_kit(tmp_path, with_sdlc=False, modules=True):
    kit = tmp_path / "kit"
    (kit / "templates/.claude/commands").mkdir(parents=True)
    (kit / "docs").mkdir()
    shutil.copy(KIT / "install.py", kit)
    shutil.copy(KIT / "install.sh", kit)
    if with_sdlc:
        shutil.copytree(KIT / "sdlc", kit / "sdlc", ignore=shutil.ignore_patterns("__pycache__"))
    if modules:
        for name, need, routines in (("done", "your changes run in production.", ["ship-and-verify", "morning"]),
                                     ("fleet", "one coordinator runs many lanes.", [])):
            d = kit / "templates/modules" / name
            (d / "commands").mkdir(parents=True)
            (d / "brief.md").write_text(f"# Module: {name}\n\n**Adds:** the {name} rules.\n\n"
                                        f"**You need it when:** {need}\n\n## A {name} rule\n\n"
                                        f"Hold {ph('DONE_FLOOR') if name == 'done' else 'nothing'}.\n")
            for r in routines:
                (d / "commands" / f"{r}.md").write_text(f"# {r}\n\nOn {ph('DEFAULT_BRANCH')}.\n")
    (kit / "templates/AGENTS.md").write_text(f"# {ph('PROJECT_NAME')}\n\nMerge {ph('DEFAULT_BRANCH')}.\n")
    (kit / "templates/CLAUDE.md").write_text("Read AGENTS.md.\n")
    (kit / "templates/README.md").write_text("notes for kit maintainers\n")
    for name in ("lane", "coordinator", "succession"):
        (kit / f"templates/.claude/commands/{name}.md").write_text(f"# {name}\n\nOn {ph('DEFAULT_BRANCH')}.\n")
    (kit / "docs/getting-started.md").write_text(f"# Start\n\n| `{ph('DEFAULT_BRANCH')}` | your branch |\n")
    (kit / "docs/receipts.md").write_text("# Receipts\n")
    return kit


def run(kit, *args):
    return subprocess.run(["bash", str(kit / "install.sh"), *map(str, args)], capture_output=True,
                          text=True, env=GIT_ENV)


def test_install_globs_templates_and_guides_and_is_idempotent(tmp_path):
    kit, target = fake_kit(tmp_path), tmp_path / "repo"
    target.mkdir()
    cp = run(kit, target)
    assert cp.returncode == 0, cp.stdout + cp.stderr
    assert "8 written" in cp.stdout  # seven files plus the starter .sdlc/stop-paths
    assert (target / "AGENTS.md").read_text().startswith("# ")
    assert (target / ".claude/commands/succession.md").exists()
    assert (target / "docs/ai-native-sdlc/getting-started.md").exists()
    assert (target / "docs/ai-native-sdlc/receipts.md").exists()
    assert not (target / "README.md").exists()
    again = run(kit, target)
    assert again.returncode == 0 and "0 written, 8 unchanged" in again.stdout


def test_install_lists_every_unfilled_placeholder_once_with_the_guide(tmp_path):
    kit, target = fake_kit(tmp_path), tmp_path / "repo"
    target.mkdir()
    cp = run(kit, target)
    assert "2 placeholders to fill" in cp.stdout
    assert "docs/ai-native-sdlc/getting-started.md" in cp.stdout
    lines = [line for line in cp.stdout.splitlines() if line.strip().startswith(OPEN)]
    assert [line.split()[0] for line in lines] == [ph("DEFAULT_BRANCH"), ph("PROJECT_NAME")]
    assert ".claude/commands/lane.md" in lines[0] and "AGENTS.md" in lines[1]
    # a placeholder the adopter filled in no longer shows
    (target / "AGENTS.md").write_text("# widget\n\nMerge main.\n")
    (target / ".claude/commands").mkdir(exist_ok=True)
    for name in ("lane", "coordinator", "succession"):
        (target / f".claude/commands/{name}.md").write_text(f"# {name}\n\nOn main.\n")
    cp = run(kit, target)
    assert "no unfilled placeholders" in cp.stdout


def test_install_never_overwrites_a_customised_file_without_force(tmp_path):
    kit, target = fake_kit(tmp_path), tmp_path / "repo"
    (target / ".claude/commands").mkdir(parents=True)
    (target / "docs/ai-native-sdlc").mkdir(parents=True)
    (target / "AGENTS.md").write_text("# ours\n")
    (target / "docs/ai-native-sdlc/receipts.md").write_text("# our notes\n")
    old = ".claude/commands/" + "sub-" + "qb.md"  # the 2.0 name of the coordinator routine
    (target / old).write_text("# old\n")
    cp = run(kit, target)
    assert "kept       AGENTS.md" in cp.stdout and (target / "AGENTS.md").read_text() == "# ours\n"
    assert "kept       docs/ai-native-sdlc/receipts.md" in cp.stdout
    assert (target / "docs/ai-native-sdlc/receipts.md").read_text() == "# our notes\n"
    assert f"{old} is now .claude/commands/coordinator.md" in cp.stdout
    assert (target / old).exists()  # never deleted
    forced = run(kit, target, "--force")
    assert forced.returncode == 0 and (target / "AGENTS.md").read_text().startswith("# " + OPEN)
    assert (target / old).exists()  # --force overwrites; it still never deletes


def test_commands_dir_puts_routines_where_another_tool_looks(tmp_path):
    kit, target = fake_kit(tmp_path), tmp_path / "repo"
    target.mkdir()
    cp = run(kit, target, "--commands-dir", ".prompts/sdlc")
    assert cp.returncode == 0, cp.stdout + cp.stderr
    assert (target / ".prompts/sdlc/lane.md").exists()
    assert not (target / ".claude").exists()
    assert ".prompts/sdlc/lane.md" in cp.stdout
    for bad in ("../outside", "/abs/path"):
        out = run(kit, target, "--commands-dir", bad)
        assert out.returncode == 1 and "relative path inside the target" in out.stdout
    assert not (tmp_path / "outside").exists()


def test_install_into_a_missing_directory_fails_cleanly(tmp_path):
    cp = run(fake_kit(tmp_path), tmp_path / "nope")
    assert cp.returncode == 1 and "not a directory" in cp.stdout


def test_install_without_templates_or_guides_exits_non_zero_and_writes_nothing(tmp_path):
    for missing in ("templates", "docs"):
        kit = fake_kit(tmp_path / missing)
        shutil.rmtree(kit / missing)
        target = tmp_path / missing / "repo"
        target.mkdir()
        cp = run(kit, target)
        assert cp.returncode == 2, (missing, cp.stdout)
        assert "the kit is incomplete" in cp.stdout
        assert list(target.iterdir()) == []


def test_install_help():
    for cmd in ([sys.executable, str(KIT / "install.py"), "--help"], ["bash", str(KIT / "install.sh"), "--help"]):
        cp = subprocess.run(cmd, capture_output=True, text=True)
        assert cp.returncode == 0 and "templates/.claude/commands/*.md" in cp.stdout and "--commands-dir" in cp.stdout


def test_check_writes_nothing_and_reads_three_states(tmp_path):
    kit = fake_kit(tmp_path)
    target = tmp_path / "repo"
    target.mkdir()
    r = run(kit, target, "--check")
    assert r.returncode == 2 and "cannot-measure" in r.stdout  # nothing installed yet
    assert not any(target.iterdir())
    run(kit, target)
    r = run(kit, target, "--check")
    assert r.returncode == 1 and "breach" in r.stdout and "DEFAULT_BRANCH" in r.stdout
    for p in target.rglob("*.md"):
        p.write_text(p.read_text().replace(ph("DEFAULT_BRANCH"), "main").replace(ph("PROJECT_NAME"), "demo"))
    before = {p: p.read_bytes() for p in target.rglob("*") if p.is_file()}
    r = run(kit, target, "--check")
    assert r.returncode == 0 and "clear" in r.stdout
    assert before == {p: p.read_bytes() for p in target.rglob("*") if p.is_file()}


def test_install_refuses_a_repo_adopted_with_adopt_py(tmp_path):
    kit = fake_kit(tmp_path)
    target = tmp_path / "repo"
    (target / ".sdlc").mkdir(parents=True)
    (target / ".sdlc/edition.json").write_text("{}")
    r = run(kit, target)
    assert r.returncode == 1 and "adopt.py" in r.stdout
    assert not (target / "AGENTS.md").exists()
    r = run(kit, target, "--force")
    assert r.returncode == 0 and (target / "AGENTS.md").exists()


# ------------------------------------------------------------- round 3: modules, inference, hook

def modules_kit(tmp_path, with_sdlc=False):
    """A fake kit whose core brief carries the managed modules block and the three inferable slots."""
    kit = fake_kit(tmp_path, with_sdlc=with_sdlc)
    (kit / "templates/AGENTS.md").write_text(
        f"# {ph('PROJECT_NAME')}\n\nMerge to {ph('DEFAULT_BRANCH')}. Test with `{ph('TEST_CMD')}`.\n\n"
        f"## Modules\n\n{BEGIN}\nNo modules installed.\n{END}\n\n## Closing Note\n")
    return kit


def block(text):
    """The managed block, with its line wrapping folded to single spaces."""
    return " ".join(text[text.index(BEGIN):text.index(END) + len(END)].split())


def test_list_modules_names_what_each_adds_and_when(tmp_path):
    kit = fake_kit(tmp_path)
    cp = run(kit, "--list-modules")
    assert cp.returncode == 0, cp.stdout + cp.stderr
    assert "2 modules" in cp.stdout
    assert "Adds: the done rules." in cp.stdout and "You need it when: your changes run in production." in cp.stdout
    assert "Routines: morning, ship-and-verify" in cp.stdout and "Routines: none" in cp.stdout


def test_with_installs_modules_and_rewrites_only_the_block(tmp_path):
    kit, target = modules_kit(tmp_path), tmp_path / "repo"
    target.mkdir()
    assert run(kit, target, "--no-infer").returncode == 0
    agents = target / "AGENTS.md"
    assert "`./install.sh <this repo> --with <name>`" in block(agents.read_text())
    agents.write_text(agents.read_text().replace("## Closing Note", "## Closing Note\n\nOur own words.\n"))
    cp = run(kit, target, "--no-infer", "--with", "done")
    assert cp.returncode == 0, cp.stdout + cp.stderr
    assert (target / "docs/ai-native-sdlc/modules/done.md").read_text().startswith("# Module: done")
    assert (target / ".claude/commands/ship-and-verify.md").exists()
    assert (target / ".claude/commands/morning.md").exists()
    assert "updated    AGENTS.md modules block (done)" in cp.stdout
    text = agents.read_text()
    assert "Our own words." in text  # outside the block: untouched
    b = block(text)
    assert "`docs/ai-native-sdlc/modules/done.md`" in b and "your changes run in production." in b
    assert "Routines: morning, ship-and-verify." in b and "fleet" not in b
    assert "kept       AGENTS.md" in cp.stdout  # we customised it; only the block moved
    again = run(kit, target, "--no-infer", "--with", "done")
    assert "0 written" in again.stdout and "unchanged  AGENTS.md modules block (done)" in again.stdout
    cp = run(kit, target, "--no-infer", "--with", "fleet")
    b = block(agents.read_text())
    assert "**done**" in b and "**fleet**" in b and "one coordinator runs many lanes." in b
    assert "DONE_FLOOR" in cp.stdout  # the module's placeholder is listed too


def test_all_installs_every_module(tmp_path):
    kit, target = modules_kit(tmp_path), tmp_path / "repo"
    target.mkdir()
    cp = run(kit, target, "--all", "--no-infer")
    assert cp.returncode == 0
    assert sorted(p.name for p in (target / "docs/ai-native-sdlc/modules").iterdir()) == ["done.md", "fleet.md"]


def test_unknown_module_installs_nothing(tmp_path):
    kit, target = modules_kit(tmp_path), tmp_path / "repo"
    target.mkdir()
    cp = run(kit, target, "--with", "done,nosuch")
    assert cp.returncode == 1 and "unknown module(s): nosuch" in cp.stdout and "done, fleet" in cp.stdout
    assert list(target.iterdir()) == []


def test_missing_markers_print_the_block_and_edit_nothing(tmp_path):
    kit, target = modules_kit(tmp_path), tmp_path / "repo"
    target.mkdir()
    (target / "AGENTS.md").write_text("# ours, no block\n")
    cp = run(kit, target, "--no-infer", "--with", "done")
    assert cp.returncode == 0
    assert (target / "AGENTS.md").read_text() == "# ours, no block\n"
    assert "has no modules block" in cp.stdout and BEGIN in cp.stdout and "modules/done.md" in cp.stdout


def test_check_covers_installed_modules_and_the_block(tmp_path):
    kit, target = modules_kit(tmp_path), tmp_path / "repo"
    target.mkdir()
    run(kit, target, "--no-infer", "--with", "done")
    for p in target.rglob("*.md"):
        if "ai-native-sdlc/" in str(p) and "modules" not in str(p):
            continue
        t = p.read_text()
        for name, v in (("PROJECT_NAME", "demo"), ("DEFAULT_BRANCH", "main"), ("TEST_CMD", "make test")):
            t = t.replace(ph(name), v)
        p.write_text(t)
    r = run(kit, target, "--check")
    assert r.returncode == 1 and "DONE_FLOOR" in r.stdout and "docs/ai-native-sdlc/modules/done.md" in r.stdout
    mod = target / "docs/ai-native-sdlc/modules/done.md"
    mod.write_text(mod.read_text().replace(ph("DONE_FLOOR"), "14"))
    r = run(kit, target, "--check")
    assert r.returncode == 0 and "clear" in r.stdout, r.stdout
    agents = target / "AGENTS.md"
    agents.write_text(agents.read_text().replace("**done**", "**gone**"))
    r = run(kit, target, "--check")
    assert r.returncode == 1 and "modules block" in r.stdout


def test_inference_fills_new_files_only_and_names_each_source(tmp_path):
    kit = modules_kit(tmp_path, with_sdlc=True)
    target = make_repo(tmp_path / "widget", {"pyproject.toml": '[project]\nname = "widget-app"\n',
                                             "tests/test_a.py": "def test_a():\n    assert True\n"}, remote=None)
    (target / ".claude/commands").mkdir(parents=True)
    (target / ".claude/commands/lane.md").write_text(f"# ours\n\n{ph('DEFAULT_BRANCH')}\n")
    cp = run(kit, target)
    assert cp.returncode == 0, cp.stdout + cp.stderr
    assert "PROJECT_NAME    widget-app" in cp.stdout and "from pyproject.toml" in cp.stdout
    assert "DEFAULT_BRANCH  main" in cp.stdout and "from local branches" in cp.stdout
    assert "TEST_CMD" in cp.stdout and "-m pytest" in cp.stdout and "tests/ holds test_*.py files" in cp.stdout
    text = (target / "AGENTS.md").read_text()
    assert text.startswith("# widget-app\n") and "Merge to main." in text and "-m pytest`" in text
    assert (target / ".claude/commands/lane.md").read_text() == f"# ours\n\n{ph('DEFAULT_BRANCH')}\n"
    assert (target / ".claude/commands/coordinator.md").read_text().endswith("On main.\n")
    assert ph("DEFAULT_BRANCH") in (target / "docs/ai-native-sdlc/getting-started.md").read_text()  # guides untouched
    again = run(kit, target)
    assert "0 written, 8 unchanged, 1 kept" in again.stdout  # filled files read as unchanged; ours is kept
    assert "kept       .claude/commands/lane.md" in again.stdout


def test_no_infer_and_unconfident_values_leave_placeholders(tmp_path):
    kit = modules_kit(tmp_path, with_sdlc=True)
    target = make_repo(tmp_path / "plain", {"README.md": "# x\n"}, remote=None)
    cp = run(kit, target)
    assert "PROJECT_NAME    not filled" in cp.stdout and "only the directory name" in cp.stdout
    assert "TEST_CMD        not filled" in cp.stdout
    assert ph("PROJECT_NAME") in (target / "AGENTS.md").read_text()
    other = make_repo(tmp_path / "other", {"pyproject.toml": '[project]\nname = "w"\n'}, remote=None)
    cp = run(kit, other, "--no-infer")
    assert "inference: off" in cp.stdout and ph("PROJECT_NAME") in (other / "AGENTS.md").read_text()


def _push(repo):
    # The install commit adds .sdlc/stop-paths and .sdlc/digest.py: a gate change, which a person
    # other than its author ("t") approves. These tests are about the test half of the hook.
    return subprocess.run(["git", "-C", str(repo), "push", "-q", "origin", "main"], capture_output=True,
                          text=True, env={**GIT_ENV, "SDLC_APPROVED": "Dana"})


def test_hook_blocks_on_breach_and_cannot_measure_then_allows(tmp_path):
    kit = modules_kit(tmp_path, with_sdlc=True)
    target = make_repo(tmp_path / "app", {"status.txt": "fail\n"}, remote=None)
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, env=GIT_ENV)
    git(target, "remote", "add", "origin", str(bare))
    cp = run(kit, target, "--hook", "--test-command", "grep -q pass status.txt")
    assert cp.returncode == 0, cp.stdout + cp.stderr
    hook = target / ".git/hooks/pre-push"
    assert hook.stat().st_mode & 0o777 == 0o755 and hook.read_text().startswith("#!/bin/sh\n")
    assert "TEST_CMD='grep -q pass status.txt'" in hook.read_text()
    git(target, "add", "-A")
    git(target, "commit", "-q", "-m", "install")
    p = _push(target)
    assert p.returncode != 0 and "breach: the tests failed" in p.stderr
    (target / "status.txt").write_text("pass\n")
    p = _push(target)
    assert p.returncode != 0 and "cannot-measure: the tree is not quiet" in p.stderr
    git(target, "commit", "-q", "-am", "fix")
    p = _push(target)
    assert p.returncode == 0, p.stderr
    assert "clear: the tests passed" in p.stderr
    again = run(kit, target, "--hook")
    assert again.returncode == 0 and "already the kit's current hook; unchanged" in again.stdout
    assert "grep -q pass" in hook.read_text()  # its TEST_CMD is kept


def test_hook_blocks_when_the_command_is_missing(tmp_path):
    kit = modules_kit(tmp_path, with_sdlc=True)
    target = make_repo(tmp_path / "app", {"a.txt": "a\n"}, remote=None)
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, env=GIT_ENV)
    git(target, "remote", "add", "origin", str(bare))
    assert run(kit, target, "--hook", "--no-infer", "--test-command", "no-such-tool-zz --run").returncode == 0
    git(target, "add", "-A")
    git(target, "commit", "-q", "-m", "install")
    p = _push(target)
    assert p.returncode != 0 and "cannot-measure: the test command 'no-such-tool-zz' was not found" in p.stderr


def test_hook_refused_without_a_test_command_or_a_repository(tmp_path):
    kit = modules_kit(tmp_path, with_sdlc=True)
    target = make_repo(tmp_path / "docs-only", {"README.md": "# x\n"}, remote=None)
    cp = run(kit, target, "--hook")
    assert cp.returncode == 1 and "no test command is known" in cp.stdout and "--test-command" in cp.stdout
    assert not (target / ".git/hooks/pre-push").exists()
    plain = tmp_path / "plain"
    plain.mkdir()
    cp = run(kit, plain, "--hook", "--test-command", "true")
    assert cp.returncode == 1 and "not a git repository" in cp.stdout
