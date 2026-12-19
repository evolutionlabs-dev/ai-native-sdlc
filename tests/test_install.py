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
    cp = run(kit, target, "--no-infer")  # no defaults either, so both blanks show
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
    assert forced.returncode == 0 and (target / "AGENTS.md").read_text().startswith("# repo\n")  # a default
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
    assert "routines: morning, ship-and-verify" in cp.stdout and "routines: none" in cp.stdout
    # done's brief holds DONE_FLOOR; its routines hold DEFAULT_BRANCH, which the core already holds
    assert "  done: 1 blank (0 are tools you build)" in cp.stdout
    assert "  fleet: 0 blanks (0 are tools you build)" in cp.stdout


def test_brief_line_reads_a_wrapped_paragraph():
    sys.path.insert(0, str(KIT))
    import install
    text = "# Module: x\n\n**Adds:** one\nand two.\n\n**You need it when:** three\nfour.\n## H\n"
    assert install.brief_line(text, "Adds") == "one and two."
    assert install.brief_line(text, "You need it when") == "three four."
    assert install.brief_line("**Adds:** solo\n**You need it when:** x\n", "Adds") == "solo"


def test_list_modules_counts_blanks_and_tools_from_the_module_files(tmp_path):
    kit = fake_kit(tmp_path)
    d = kit / "templates/modules/done"
    (d / "commands/morning.md").write_text(f"# morning\n\nRun `{ph('QUEUE_BOARD_CMD')}` on {ph('DEFAULT_BRANCH')}, "
                                           f"then `{ph('DONE_TRACKER_CMD')}` and `{ph('QUEUE_BOARD_CMD')}`.\n")
    (d / "brief.md").write_text((d / "brief.md").read_text() + f"See {ph('DEPLOY_HEALTH_PATH')}.\n")
    cp = run(kit, "--list-modules")
    # DONE_FLOOR, DEPLOY_HEALTH_PATH, DONE_TRACKER_CMD, QUEUE_BOARD_CMD: 4 distinct, 2 of them *_CMD
    assert "  done: 4 blanks (2 are tools you build)" in cp.stdout, cp.stdout


def test_list_modules_counts_match_the_real_module_files():
    import re
    sys.path.insert(0, str(KIT))
    import install
    pat = re.compile(re.escape(OPEN) + r"([A-Z][A-Z0-9_]*)" + re.escape(CLOSE))
    core = set()
    for f in install.template_files():
        core |= set(pat.findall(f.read_text()))
    cp = subprocess.run([sys.executable, str(KIT / "install.py"), "--list-modules"], capture_output=True, text=True)
    assert cp.returncode == 0
    for d in sorted((KIT / "templates/modules").iterdir()):
        if not (d / "brief.md").is_file():
            continue
        found = set()
        for f in [d / "brief.md", *sorted(d.glob("commands/*.md"))]:
            found |= set(pat.findall(f.read_text()))
        blanks = found - core
        tools = [b for b in blanks if b.endswith("_CMD")]
        n, t = len(blanks), len(tools)
        want = (f"  {d.name}: {n} blank{'' if n == 1 else 's'} "
                f"({t} {'is a tool' if t == 1 else 'are tools'} you build)")
        assert want in cp.stdout, d.name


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
    flat = " ".join(cp.stdout.split())  # the value column widens to the longest name
    assert "PROJECT_NAME widget-app from pyproject.toml" in flat
    assert "DEFAULT_BRANCH main from local branches" in flat
    assert "STANDING_ORDERS_PATH docs/standing-orders.md default" in flat
    assert "TEST_CMD" in cp.stdout and "-m pytest" in cp.stdout and "tests/ holds test_*.py files" in cp.stdout
    text = (target / "AGENTS.md").read_text()
    assert text.startswith("# widget-app\n") and "Merge to main." in text and "-m pytest`" in text
    assert (target / ".claude/commands/lane.md").read_text() == f"# ours\n\n{ph('DEFAULT_BRANCH')}\n"
    assert (target / ".claude/commands/coordinator.md").read_text().endswith("On main.\n")
    assert ph("DEFAULT_BRANCH") in (target / "docs/ai-native-sdlc/getting-started.md").read_text()  # guides untouched
    again = run(kit, target)
    assert "0 written, 8 unchanged, 1 kept" in again.stdout  # filled files read as unchanged; ours is kept
    assert "kept       .claude/commands/lane.md" in again.stdout


def test_no_infer_and_unconfident_values_leave_placeholders_and_defaults_fill_the_name(tmp_path):
    kit = modules_kit(tmp_path, with_sdlc=True)
    target = make_repo(tmp_path / "plain", {"README.md": "# x\n"}, remote=None)
    cp = run(kit, target)
    flat = " ".join(cp.stdout.split())
    assert "PROJECT_NAME plain default: the directory name; change it with --set" in flat
    assert "TEST_CMD not filled" in flat  # a test command is never a default
    assert (target / "AGENTS.md").read_text().startswith("# plain\n")
    assert ph("TEST_CMD") in (target / "AGENTS.md").read_text()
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


def test_hook_refuses_every_push_while_a_brake_file_exists(tmp_path):
    kit = modules_kit(tmp_path, with_sdlc=True)
    target = make_repo(tmp_path / "app", {"a.txt": "a\n"}, remote=None)
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, env=GIT_ENV)
    git(target, "remote", "add", "origin", str(bare))
    cp = run(kit, target, "--hook", "--test-command", "true")
    assert cp.returncode == 0, cp.stdout + cp.stderr
    git(target, "add", "-A")
    git(target, "commit", "-q", "-m", "install")
    (target / "BRAKE").write_text("")
    git(target, "add", "BRAKE")
    git(target, "commit", "-q", "-m", "pull the brake")
    p = _push(target)
    assert p.returncode != 0 and "BRAKE is on" in p.stderr and "rm BRAKE" in p.stderr, p.stderr
    (target / "BRAKE").unlink()
    git(target, "commit", "-q", "-am", "lift the brake")
    p = _push(target)
    assert p.returncode == 0, p.stderr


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


# ------------------------------------------------------------- round 7: the standing-orders stub, --set

ORDERS = "docs/standing-orders.md"


def orders_kit(tmp_path, stub=True):
    """A fake kit whose core brief holds the standing-orders slot, plus the stub template."""
    kit = modules_kit(tmp_path, with_sdlc=True)
    agents = kit / "templates/AGENTS.md"
    agents.write_text(agents.read_text() + f"\n- Standing orders live at: {ph('STANDING_ORDERS_PATH')}\n")
    if stub:
        shutil.copy(KIT / "templates/standing-orders.md", kit / "templates")
    return kit


def test_the_stub_template_is_short_wrapped_and_says_what_it_must():
    text = (KIT / "templates/standing-orders.md").read_text()
    lines = text.splitlines()
    assert len(lines) < 25 and all(len(line) <= 80 for line in lines)
    assert lines[0].startswith("# ")
    flat = " ".join(text.split())
    assert ("Standing orders are what the human has decided once and for all; agents read them before "
            "acting.") in flat
    assert "never invents or changes one" in flat
    orders = text.index("## Orders")
    stop = text.index("## Stop paths")
    between = text[orders:stop]
    assert "<!--" in between and "-->" in between  # one commented example, no live order
    assert not [l for l in between.split("-->")[1].splitlines() if l.strip()]
    assert "see .sdlc/stop-paths" in text[stop:].lower()
    assert OPEN not in text


def test_the_stub_is_written_once_by_default_and_never_overwritten(tmp_path):
    kit = orders_kit(tmp_path)
    target = make_repo(tmp_path / "app", {"README.md": "# app\n"}, remote=None)
    cp = run(kit, target)
    assert cp.returncode == 0, cp.stdout + cp.stderr
    assert "STANDING_ORDERS_PATH" in cp.stdout and f"{ORDERS}" in cp.stdout and "default" in cp.stdout
    assert f"wrote      {ORDERS}  (the standing-orders stub" in cp.stdout
    stub = target / ORDERS
    assert stub.read_text() == (KIT / "templates/standing-orders.md").read_text()
    assert f"Standing orders live at: {ORDERS}" in (target / "AGENTS.md").read_text()
    assert not (target / "standing-orders.md").exists()  # the stub is not a root template
    stub.write_text("# Our orders\n\n- 2026-01-01: ship on Tuesdays.\n")
    for extra in ((), ("--force",)):
        cp = run(kit, target, *extra)
        assert cp.returncode == 0, cp.stdout
        assert f"unchanged  {ORDERS}  (your standing orders; never overwritten" in cp.stdout
        assert stub.read_text() == "# Our orders\n\n- 2026-01-01: ship on Tuesdays.\n"


def test_an_explicit_value_with_an_existing_file_writes_nothing(tmp_path):
    kit = orders_kit(tmp_path)
    target = make_repo(tmp_path / "app", {"ops/orders.md": "# ours\n"}, remote=None)
    cp = run(kit, target, "--set", "STANDING_ORDERS_PATH=ops/orders.md")
    assert cp.returncode == 0, cp.stdout + cp.stderr
    assert "from --set" in cp.stdout
    assert "Standing orders live at: ops/orders.md" in (target / "AGENTS.md").read_text()
    assert (target / "ops/orders.md").read_text() == "# ours\n"
    assert "unchanged  ops/orders.md" in cp.stdout and "wrote      ops/orders.md" not in cp.stdout
    assert not (target / ORDERS).exists()  # the default is not used either


def test_an_explicit_value_writes_the_stub_where_it_points(tmp_path):
    kit = orders_kit(tmp_path)
    target = make_repo(tmp_path / "app", {"README.md": "# app\n"}, remote=None)
    cp = run(kit, target, "--no-infer", "--set", "STANDING_ORDERS_PATH=ops/orders.md",
             "--set", "BRAKE_LOCATION=ops/brake")
    assert cp.returncode == 0, cp.stdout + cp.stderr
    assert (target / "ops/orders.md").is_file() and not (target / ORDERS).exists()
    assert "--set values still apply" in cp.stdout


def test_no_stub_when_the_slot_is_not_filled_now(tmp_path):
    kit = orders_kit(tmp_path)
    target = make_repo(tmp_path / "app", {"README.md": "# app\n"}, remote=None)
    cp = run(kit, target, "--no-infer")
    assert cp.returncode == 0 and not (target / ORDERS).exists()
    assert "STANDING_ORDERS_PATH" in cp.stdout.split("placeholders to fill")[1]
    (target / "AGENTS.md").unlink()
    (target / "AGENTS.md").write_text("# ours\n")  # kept: nothing filled, so no stub
    cp = run(kit, target)
    assert "kept       AGENTS.md" in cp.stdout and not (target / ORDERS).exists()


def test_an_existing_value_in_agents_md_wins_over_the_default(tmp_path):
    kit = orders_kit(tmp_path)
    target = make_repo(tmp_path / "app", {"AGENTS.md": "# ours\n\n- Standing orders live at: rules/ORDERS.md\n"},
                       remote=None)
    cp = run(kit, target, "--force")
    assert cp.returncode == 0, cp.stdout
    assert "rules/ORDERS.md" in cp.stdout and "from AGENTS.md" in cp.stdout
    assert (target / "rules/ORDERS.md").is_file() and not (target / ORDERS).exists()


def test_a_value_that_is_not_a_path_inside_the_target_writes_no_stub(tmp_path):
    kit = orders_kit(tmp_path)
    for i, bad in enumerate(("https://wiki.example.com/orders", "../outside.md", "/etc/orders.md", "the wiki")):
        target = make_repo(tmp_path / f"app{i}", {"README.md": "# app\n"}, remote=None)
        cp = run(kit, target, "--set", f"STANDING_ORDERS_PATH={bad}")
        assert cp.returncode == 0, cp.stdout
        assert "no standing-orders stub written" in cp.stdout, bad
    assert not (tmp_path / "outside.md").exists()


def test_set_rejects_a_malformed_value_and_check(tmp_path):
    kit = orders_kit(tmp_path)
    target = make_repo(tmp_path / "app", {"README.md": "# app\n"}, remote=None)
    for bad in ("lowercase=x", "NOVALUE", "NAME="):
        cp = run(kit, target, "--set", bad)
        assert cp.returncode == 2 and "NAME=VALUE" in cp.stderr, bad
    cp = run(kit, target, "--check", "--set", "BRAKE_LOCATION=x")
    assert cp.returncode == 2 and "--set" in cp.stderr
    assert not (target / "AGENTS.md").exists()


def test_the_real_core_install_leaves_no_blanks_and_names_each_default(tmp_path):
    target = make_repo(tmp_path / "widget", {"pyproject.toml": '[project]\nname = "widget"\n',
                                             "tests/test_a.py": "def test_a():\n    assert True\n"}, remote=None)
    install = [sys.executable, str(KIT / "install.py"), str(target)]
    cp = subprocess.run(install, capture_output=True, text=True, env=GIT_ENV)
    assert cp.returncode == 0, cp.stdout + cp.stderr
    assert "no unfilled placeholders in the installed templates" in cp.stdout, cp.stdout
    flat = " ".join(cp.stdout.split())
    assert "BRANCH_PREFIX agent default: the kit's example; change it with --set" in flat
    assert ("BRAKE_LOCATION a BRAKE file at the repository root; any maintainer default: the kit's example"
            in flat)
    assert "PROJECT_NAME widget from pyproject.toml" in flat  # a found value wins over the default
    agents = (target / "AGENTS.md").read_text()
    assert "under `agent/`" in agents and "a BRAKE file at the repository root; any maintainer" in agents
    assert (target / ORDERS).is_file() and f"wrote      {ORDERS}" in cp.stdout
    check = subprocess.run(install + ["--check"], capture_output=True, text=True, env=GIT_ENV)
    assert check.returncode == 0 and "clear" in check.stdout, check.stdout


def test_no_infer_fills_no_default_and_check_still_fails(tmp_path):
    target = make_repo(tmp_path / "widget", {"README.md": "# x\n"}, remote=None)
    install = [sys.executable, str(KIT / "install.py"), str(target)]
    cp = subprocess.run(install + ["--no-infer"], capture_output=True, text=True, env=GIT_ENV)
    assert cp.returncode == 0, cp.stdout + cp.stderr
    tail = cp.stdout.split("placeholders to fill")[1]
    listed = [l.split()[0] for l in tail.splitlines() if l.strip().startswith(OPEN)]
    for name in ("BRAKE_LOCATION", "BRANCH_PREFIX", "PROJECT_NAME"):
        assert ph(name) in listed, (name, listed)
    check = subprocess.run(install + ["--check"], capture_output=True, text=True, env=GIT_ENV)
    assert check.returncode == 1 and "breach" in check.stdout and ph("BRANCH_PREFIX") in check.stdout


def test_set_wins_over_a_default(tmp_path):
    target = make_repo(tmp_path / "widget", {"README.md": "# x\n"}, remote=None)
    cp = subprocess.run([sys.executable, str(KIT / "install.py"), str(target), "--set", "BRANCH_PREFIX=lane"],
                        capture_output=True, text=True, env=GIT_ENV)
    assert cp.returncode == 0, cp.stdout + cp.stderr
    flat = " ".join(cp.stdout.split())
    assert "BRANCH_PREFIX lane from --set" in flat and "BRANCH_PREFIX agent" not in flat
    assert "under `lane/`" in (target / "AGENTS.md").read_text()


# ------------------------------------------------------------- round 9: --set fills an existing file (decision 57)

def test_set_fills_a_placeholder_left_in_a_hand_edited_file_and_nothing_else(tmp_path):
    kit = modules_kit(tmp_path)
    target = tmp_path / "repo"
    target.mkdir()
    assert run(kit, target, "--no-infer", "--with", "done").returncode == 0
    agents = target / "AGENTS.md"
    edited = agents.read_text().replace("## Closing Note\n", "## Closing Note\n\nOur own rule, {{lower}}, $"
                                        + ph("PROJECT_NAME") + " stays.\n")
    agents.write_bytes(edited.replace("\n", "\r\n").encode())  # CRLF, a hand edit and a placeholder
    lane = target / ".claude/commands/lane.md"
    assert ph("DEFAULT_BRANCH") in lane.read_text()  # unchanged from the kit, still unfilled
    cp = run(kit, target, "--no-infer", "--set", "PROJECT_NAME=widget", "--set", "DONE_FLOOR=one green day",
             "--set", "DEFAULT_BRANCH=trunk")
    assert cp.returncode == 0, cp.stdout + cp.stderr
    out = cp.stdout
    for name, rel in (("PROJECT_NAME", "AGENTS.md"), ("DEFAULT_BRANCH", "AGENTS.md"),
                      ("DEFAULT_BRANCH", ".claude/commands/lane.md"),
                      ("DONE_FLOOR", "docs/ai-native-sdlc/modules/done.md"),
                      ("DEFAULT_BRANCH", ".claude/commands/ship-and-verify.md")):
        assert f"filled     {name} in {rel}" in out, (name, rel, out)
    assert "kept       AGENTS.md" in out and "unchanged  .claude/commands/lane.md" not in out
    want = edited.replace(ph("PROJECT_NAME") + "\n", "widget\n", 1).replace(ph("DEFAULT_BRANCH"), "trunk")
    assert agents.read_bytes() == want.replace("\n", "\r\n").encode()  # only the tokens changed
    assert "Our own rule, {{lower}}, $" + ph("PROJECT_NAME") + " stays." in agents.read_text()
    assert "On trunk." in lane.read_text()
    assert "Hold one green day." in (target / "docs/ai-native-sdlc/modules/done.md").read_text()
    assert ph("DEFAULT_BRANCH") in (target / "docs/ai-native-sdlc/getting-started.md").read_text()  # a guide
    assert "placeholder(s) filled in existing files" in out
    # --check reflects it: only TEST_CMD is left.
    check = run(kit, target, "--check")
    assert check.returncode == 1 and "1 placeholder(s) unfilled" in check.stdout, check.stdout
    assert ph("TEST_CMD") in check.stdout and ph("PROJECT_NAME") not in check.stdout
    again = run(kit, target, "--no-infer", "--set", "TEST_CMD=make test")
    assert "filled     TEST_CMD in AGENTS.md" in again.stdout
    assert run(kit, target, "--check").returncode == 0
    quiet = run(kit, target, "--no-infer", "--set", "TEST_CMD=make test")
    assert "  filled     " not in quiet.stdout and "filled in existing files" not in quiet.stdout


def test_inference_alone_still_never_edits_an_existing_file(tmp_path):
    kit = modules_kit(tmp_path, with_sdlc=True)
    target = make_repo(tmp_path / "plain", {"README.md": "# x\n"}, remote=None)
    assert run(kit, target, "--no-infer").returncode == 0
    (target / "pyproject.toml").write_text('[project]\nname = "widget"\n')
    before = (target / "AGENTS.md").read_text()
    cp = run(kit, target)
    assert "  filled     " not in cp.stdout and (target / "AGENTS.md").read_text() == before
    assert ph("PROJECT_NAME") in before


# ------------------------------------------------------------- the front door: --commit

INSTALLER = "ai-native-sdlc installer"


def real_install(target, *args, env=None):
    return subprocess.run([sys.executable, str(KIT / "install.py"), str(target), *map(str, args)],
                          capture_output=True, text=True, env=env or GIT_ENV)


def repo_with_remote(tmp_path, name="app"):
    target = make_repo(tmp_path / name, {"README.md": "# app\n"}, remote=None)
    bare = tmp_path / f"{name}.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, env=GIT_ENV)
    git(target, "remote", "add", "origin", str(bare))
    git(target, "push", "-q", "-u", "origin", "main")
    git(target, "remote", "set-head", "origin", "main")
    return target


def test_commit_makes_the_install_commit_and_its_first_push_passes_the_hook(tmp_path):
    target = repo_with_remote(tmp_path)
    git(target, "config", "user.name", "Dana")
    (target / "scratch.txt").write_text("not the kit's\n")
    (target / "staged.txt").write_text("someone's work in progress\n")
    git(target, "add", "staged.txt")
    cp = real_install(target, "--hook", "--commit", "--test-command", "true")
    assert cp.returncode == 0, cp.stdout + cp.stderr
    assert f"by {INSTALLER} <installer@localhost>, with Approved-by: Dana" in cp.stdout
    assert "the gate is advisory without --ci and CODEOWNERS" in cp.stdout
    assert git(target, "log", "-1", "--format=%an <%ae>|%cn").strip() == f"{INSTALLER} <installer@localhost>|{INSTALLER}"
    assert git(target, "log", "-1", "--format=%(trailers:key=Approved-by,valueonly)").strip() == "Dana"
    files = set(git(target, "show", "--name-only", "--format=", "HEAD").split())
    assert {"AGENTS.md", ".sdlc/stop-paths", ".sdlc/digest.py", "docs/standing-orders.md"} <= files
    assert "scratch.txt" not in files and "staged.txt" not in files  # never git add -A
    assert git(target, "diff", "--cached", "--name-only").split() == ["staged.txt"]  # still staged, still yours
    git(target, "reset", "-q", "staged.txt")
    env = {k: v for k, v in GIT_ENV.items() if k != "SDLC_APPROVED"}
    push = subprocess.run(["git", "-C", str(target), "push", "origin", "main"], capture_output=True, text=True,
                          env=env)
    assert push.returncode == 0, push.stderr
    assert "stop classes: 1 commit(s) approved by an Approved-by: trailer" in push.stderr
    again = real_install(target, "--commit")
    assert again.returncode == 0 and "commit: nothing to commit" in again.stdout
    assert git(target, "log", "-1", "--format=%s").startswith("Install the AI-Native SDLC Kit")


def test_the_hook_would_block_the_same_commit_approved_by_its_author(tmp_path):
    # The control for the test above: the trailer counts only because the installer is not the approver.
    target = repo_with_remote(tmp_path)
    cp = real_install(target, "--hook", "--test-command", "true")
    assert cp.returncode == 0, cp.stdout + cp.stderr
    git(target, "add", "-A")
    git(target, "commit", "-q", "-m", "install\n\nApproved-by: t")  # t is the author here
    push = subprocess.run(["git", "-C", str(target), "push", "origin", "main"], capture_output=True, text=True,
                          env={k: v for k, v in GIT_ENV.items() if k != "SDLC_APPROVED"})
    assert push.returncode != 0 and "approved by its own author" in push.stderr


def test_commit_refuses_with_no_person_to_approve_and_writes_nothing(tmp_path):
    target = make_repo(tmp_path / "app", {"README.md": "# app\n"}, remote=None)  # no user.name set
    for args, why in ((["--commit"], "no approver"),
                      (["--commit", "--approver", INSTALLER], "the installer's own identity"),
                      (["--commit", "--approver", "INSTALLER@localhost"], "the installer's own identity"),
                      (["--commit", "--approver", f"{INSTALLER.upper()} <x@example.com>"],
                       "the installer's own identity")):
        cp = real_install(target, *args)
        assert cp.returncode == 1 and "--commit refused" in cp.stdout and why in cp.stdout, (args, cp.stdout)
        assert "Nothing was written" in cp.stdout and not (target / "AGENTS.md").exists()
    plain = tmp_path / "plain"
    plain.mkdir()
    cp = real_install(plain, "--commit", "--approver", "Dana")
    assert cp.returncode == 1 and "not inside a git work tree" in cp.stdout and not any(plain.iterdir())
    cp = real_install(target, "--approver", "Dana")
    assert cp.returncode == 2 and "--approver goes with --commit" in cp.stderr
    cp = real_install(target, "--check", "--commit")
    assert cp.returncode == 2 and "--commit" in cp.stderr


def test_commit_takes_the_approver_flag_and_commits_only_what_it_wrote(tmp_path):
    target = make_repo(tmp_path / "app", {"README.md": "# app\n"}, remote=None)
    (target / "AGENTS.md").write_text("# ours\n")
    git(target, "add", "AGENTS.md")
    git(target, "commit", "-q", "-m", "our brief")
    (target / "AGENTS.md").write_text("# ours, edited, not committed\n")
    cp = real_install(target, "--commit", "--approver", "Pat Lee")
    assert cp.returncode == 0, cp.stdout + cp.stderr
    assert "kept       AGENTS.md" in cp.stdout and "Approved-by: Pat Lee" in cp.stdout
    files = git(target, "show", "--name-only", "--format=", "HEAD").split()
    assert "AGENTS.md" not in files and "CLAUDE.md" in files  # a kept file is yours: never committed
    assert git(target, "status", "--porcelain").split() == ["M", "AGENTS.md"]
