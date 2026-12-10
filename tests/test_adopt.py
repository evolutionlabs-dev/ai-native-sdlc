# SPDX-License-Identifier: MIT
import json

from conftest import make_repo, run_adopt, run_module


def tree(root):
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*"))
            if p.is_file() and ".git" not in p.relative_to(root).parts}


def gate(root):
    return run_module("sdlc.gate", str(root), cwd=root)


def test_dry_run_writes_nothing_and_shows_diff(py_repo):
    before = tree(py_repo)
    cp = run_adopt(py_repo)
    assert cp.returncode == 0, cp.stdout + cp.stderr
    assert "+++ b/AGENTS.md" in cp.stdout and "dry run: nothing written" in cp.stdout
    assert tree(py_repo) == before


def test_adopt_py_repo(py_repo):
    cp = run_adopt(py_repo, "--yes")
    assert cp.returncode == 0, cp.stdout + cp.stderr
    agents = (py_repo / "AGENTS.md").read_text()
    assert "{{" not in agents and "Run `python -m pytest`" in agents
    assert "**Run the tests** (binding)." in agents and "Why: A run that collected zero tests" in agents
    assert (py_repo / "CLAUDE.md").read_text().startswith("Read AGENTS.md")
    rec = json.loads((py_repo / ".sdlc/edition.json").read_text())
    assert rec["inferred"]["test_command"]["value"] == "python -m pytest"
    assert rec["inferred"]["project_root"]["value"] == "."
    assert set(rec["files"]) == {"AGENTS.md", "CLAUDE.md"} and "uplink" in rec["rules"]["keep"]
    g = gate(py_repo)
    assert g.returncode == 0, g.stdout + g.stderr
    assert "clear           tests" in g.stdout
    # CI exists but nothing runs the gate: reported as a breach, never counted by the gate itself
    assert "breach          push_gate" in g.stdout and "(reported, not gated)" in g.stdout


def test_adopt_with_the_kits_own_rules(py_repo):
    cp = run_adopt(py_repo, "--yes", rules=None)
    assert cp.returncode == 0, cp.stdout + cp.stderr
    agents = (py_repo / "AGENTS.md").read_text()
    assert "<!-- rule:uplink -->" in agents and "<!-- rule:stop-classes -->" in agents
    g = gate(py_repo)
    assert g.returncode == 0, g.stdout + g.stderr


def test_adopt_repo_without_tests_reads_skipped_never_blocked(bare_repo):
    cp = run_adopt(bare_repo, "--yes")
    assert cp.returncode == 0, cp.stdout + cp.stderr
    agents = (bare_repo / "AGENTS.md").read_text()
    assert "{{" not in agents
    assert "Skipped: needs test_command, which is unset (no test runner found" in agents
    assert "Skipped: needs remote" in agents
    g = gate(bare_repo)
    assert g.returncode == 0, g.stdout + g.stderr
    assert "skipped         tests" in g.stdout and "skipped         push_gate" in g.stdout
    assert "breach" not in g.stdout and "cannot-measure" not in g.stdout


def test_rerun_is_idempotent(py_repo):
    assert run_adopt(py_repo, "--yes").returncode == 0
    first = tree(py_repo)
    cp = run_adopt(py_repo, "--yes")
    assert cp.returncode == 0 and "nothing to write" in cp.stdout
    assert tree(py_repo) == first


def test_overlay_dropping_uplink_is_refused_and_nothing_written(py_repo):
    (py_repo / ".sdlc").mkdir()
    (py_repo / ".sdlc/overlay.yaml").write_text("drop: [uplink]\n")
    before = tree(py_repo)
    cp = run_adopt(py_repo, "--yes")
    assert cp.returncode == 1
    assert "refused" in cp.stdout and "uplink" in cp.stdout and "Nothing was written" in cp.stdout
    assert tree(py_repo) == before


def test_overlay_house_rule_renders(py_repo):
    (py_repo / ".sdlc").mkdir()
    (py_repo / ".sdlc/overlay.yaml").write_text(
        "rules:\n  - id: house\n    band: House rules\n    title: Tabs\n    text: Indent with tabs.\n")
    assert run_adopt(py_repo, "--yes").returncode == 0
    assert "Indent with tabs. <!-- rule:house -->" in (py_repo / "AGENTS.md").read_text()


def test_existing_files_are_never_overwritten(tmp_path):
    r = make_repo(tmp_path / "has", {"AGENTS.md": "# mine\n", "CLAUDE.md": "house notes\n", "pytest.ini": ""})
    cp = run_adopt(r, "--yes")
    assert cp.returncode == 0, cp.stdout
    assert (r / "AGENTS.md").read_text() == "# mine\n"
    assert (r / "CLAUDE.md").read_text() == "house notes\n"
    assert "rule:uplink" in (r / "AGENTS.md.sdlc-proposed").read_text()
    assert (r / "CLAUDE.md.sdlc-proposed").read_text().startswith("house notes\n\nRead AGENTS.md")
    g = gate(r)
    assert g.returncode == 1 and "breach          proposed" in g.stdout and "rule_anchors" in g.stdout
    assert run_adopt(r, "--yes").stdout.count("nothing to write") == 1  # idempotent here too


def test_hand_edit_reads_as_drift_then_readopt_proposes(py_repo):
    run_adopt(py_repo, "--yes")
    p = py_repo / "AGENTS.md"
    p.write_text(p.read_text().replace("<!-- rule:uplink -->", "") + "\nmy own line\n")
    g = gate(py_repo)
    assert g.returncode == 1
    assert "breach          edition" in g.stdout and "changed since adopt wrote it" in g.stdout
    assert "keep rules uplink" in g.stdout
    assert "move the change into .sdlc/overlay.yaml" in g.stdout
    run_adopt(py_repo, "--yes")
    assert "my own line" in p.read_text()  # the hand edit is kept; the render is proposed beside it
    assert (py_repo / "AGENTS.md.sdlc-proposed").exists()


def test_not_adopted_is_cannot_measure_and_blocks(py_repo):
    g = gate(py_repo)
    assert g.returncode == 2 and "cannot-measure  edition" in g.stdout


def test_missing_rules_reads_cannot_measure(py_repo, tmp_path):
    cp = run_adopt(py_repo, "--yes", rules=tmp_path / "absent.yaml")
    assert cp.returncode == 2 and cp.stdout.startswith("cannot-measure: no rules at")
    assert not (py_repo / "AGENTS.md").exists()


def test_boot_growth_is_red_until_acknowledged(py_repo):
    run_adopt(py_repo, "--yes")
    (py_repo / ".sdlc/overlay.yaml").write_text(
        "rules:\n  - id: extra\n    band: More\n    text: " + "words " * 40 + "\n")
    run_adopt(py_repo, "--yes")
    g = gate(py_repo)
    assert g.returncode == 1 and "breach          boot_size" in g.stdout
    ack = run_module("sdlc.ratchet", str(py_repo), "--ack", "boot_bytes", "--reason", "added a house rule",
                     cwd=py_repo)
    assert ack.returncode == 0, ack.stdout + ack.stderr
    assert gate(py_repo).returncode == 0
