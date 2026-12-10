# SPDX-License-Identifier: MIT
"""The prose installer, run against a throwaway kit so the test does not
depend on which templates other parts of the kit ship today."""
import shutil
import subprocess
import sys

from conftest import GIT_ENV, KIT


def fake_kit(tmp_path):
    kit = tmp_path / "kit"
    (kit / "templates/.claude/commands").mkdir(parents=True)
    shutil.copy(KIT / "install.py", kit)
    shutil.copy(KIT / "install.sh", kit)
    (kit / "templates/AGENTS.md").write_text("# agreement\n")
    (kit / "templates/CLAUDE.md").write_text("Read AGENTS.md.\n")
    (kit / "templates/README.md").write_text("notes for kit maintainers\n")
    for name in ("lane", "coordinator", "succession"):
        (kit / f"templates/.claude/commands/{name}.md").write_text(f"# {name}\n")
    return kit


def run(kit, *args):
    return subprocess.run(["bash", str(kit / "install.sh"), *map(str, args)], capture_output=True,
                          text=True, env=GIT_ENV)


def test_install_globs_templates_and_is_idempotent(tmp_path):
    kit, target = fake_kit(tmp_path), tmp_path / "repo"
    target.mkdir()
    cp = run(kit, target)
    assert cp.returncode == 0, cp.stdout + cp.stderr
    assert "5 written" in cp.stdout
    assert (target / "AGENTS.md").read_text() == "# agreement\n"
    assert (target / ".claude/commands/succession.md").exists()
    assert not (target / "README.md").exists()
    again = run(kit, target)
    assert again.returncode == 0 and "0 written, 5 unchanged" in again.stdout


def test_install_never_overwrites_a_customised_file_without_force(tmp_path):
    kit, target = fake_kit(tmp_path), tmp_path / "repo"
    (target / ".claude/commands").mkdir(parents=True)
    (target / "AGENTS.md").write_text("# ours\n")
    old = ".claude/commands/" + "sub-" + "qb.md"  # the 2.0 name of the coordinator routine
    (target / old).write_text("# old\n")
    cp = run(kit, target)
    assert "kept       AGENTS.md" in cp.stdout and (target / "AGENTS.md").read_text() == "# ours\n"
    assert f"{old} is now .claude/commands/coordinator.md" in cp.stdout
    assert (target / old).exists()  # never deleted
    forced = run(kit, target, "--force")
    assert forced.returncode == 0 and (target / "AGENTS.md").read_text() == "# agreement\n"


def test_install_into_a_missing_directory_fails_cleanly(tmp_path):
    cp = run(fake_kit(tmp_path), tmp_path / "nope")
    assert cp.returncode == 1 and "not a directory" in cp.stdout


def test_install_help():
    cp = subprocess.run([sys.executable, str(KIT / "install.py"), "--help"], capture_output=True, text=True)
    assert cp.returncode == 0 and "templates/.claude/commands/*.md" in cp.stdout
