# SPDX-License-Identifier: MIT
"""The prose installer, run against a throwaway kit so the test does not
depend on which templates other parts of the kit ship today."""
from __future__ import annotations

import shutil
import subprocess
import sys

from conftest import GIT_ENV, KIT

OPEN, CLOSE = "{" + "{", "}" + "}"


def ph(name: str) -> str:
    return OPEN + name + CLOSE


def fake_kit(tmp_path):
    kit = tmp_path / "kit"
    (kit / "templates/.claude/commands").mkdir(parents=True)
    (kit / "docs").mkdir()
    shutil.copy(KIT / "install.py", kit)
    shutil.copy(KIT / "install.sh", kit)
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
    assert "7 written" in cp.stdout
    assert (target / "AGENTS.md").read_text().startswith("# ")
    assert (target / ".claude/commands/succession.md").exists()
    assert (target / "docs/ai-native-sdlc/getting-started.md").exists()
    assert (target / "docs/ai-native-sdlc/receipts.md").exists()
    assert not (target / "README.md").exists()
    again = run(kit, target)
    assert again.returncode == 0 and "0 written, 7 unchanged" in again.stdout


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
