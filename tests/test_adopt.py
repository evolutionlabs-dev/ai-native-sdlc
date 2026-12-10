# SPDX-License-Identifier: MIT
import json

from conftest import PY, git, make_repo, run_adopt, run_module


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
    assert "{{" not in agents and f"Run `{PY} -m pytest`" in agents
    assert "**Run the tests** (binding)." in agents and "Why: A run that collected zero tests" in agents
    assert (py_repo / "CLAUDE.md").read_text().startswith("Read AGENTS.md")
    rec = json.loads((py_repo / ".sdlc/edition.json").read_text())
    assert rec["inferred"]["test_command"]["value"] == f"{PY} -m pytest"
    assert rec["inferred"]["project_root"]["value"] == "."
    assert set(rec["files"]) == {"AGENTS.md", "CLAUDE.md"} and "uplink" in rec["rules"]["keep"]
    assert "verdict: clear (not enforced: no hook or CI calls this gate)" in cp.stdout
    g = gate(py_repo)
    assert g.returncode == 0, g.stdout + g.stderr
    assert "clear           tests" in g.stdout and "exited 0" in g.stdout  # the gate ran the suite
    # CI exists but nothing runs the gate: reported as a breach, never counted by the gate itself
    assert "breach          push_gate" in g.stdout and "(reported, not gated)" in g.stdout
    assert "gate: clear (not enforced: no hook or CI calls this gate), push may proceed" in g.stdout


def test_adopt_with_the_kits_own_rules(py_repo):
    cp = run_adopt(py_repo, "--yes", rules=None)
    assert cp.returncode == 0, cp.stdout + cp.stderr
    agents = (py_repo / "AGENTS.md").read_text()
    assert "<!-- rule:uplink -->" in agents and "<!-- rule:stop-classes -->" in agents
    g = gate(py_repo)
    assert g.returncode == 0, g.stdout + g.stderr


def test_adopt_repo_without_tests_is_cannot_measure_never_clear(bare_repo):
    cp = run_adopt(bare_repo, "--yes")
    # adopt wrote its files, then exits with the doctor's verdict: no test command is cannot-measure
    assert cp.returncode == 2, cp.stdout + cp.stderr
    assert (bare_repo / "AGENTS.md").exists()
    agents = (bare_repo / "AGENTS.md").read_text()
    assert "{{" not in agents
    assert "Skipped: needs test_command, which is unset (no test runner found" in agents
    assert "Skipped: needs remote" in agents
    assert "cannot-measure  tests" in cp.stdout and "verdict: cannot-measure" in cp.stdout
    g = gate(bare_repo)
    assert g.returncode == 2, g.stdout + g.stderr
    assert "cannot-measure  tests" in g.stdout and "skipped         push_gate" in g.stdout
    assert "push may proceed" not in g.stdout


def test_gate_with_a_test_command_and_no_hook_reads_clear_not_enforced(bare_repo):
    run_adopt(bare_repo, "--yes")
    g = run_module("sdlc.gate", str(bare_repo), "--test-command", "python -c pass", cwd=bare_repo)
    assert g.returncode == 0, g.stdout + g.stderr
    assert "gate: clear (not enforced: no hook or CI calls this gate)" in g.stdout


def test_gate_runs_the_test_command_and_reads_its_exit_code(py_repo):
    run_adopt(py_repo, "--yes")
    (py_repo / "tests/test_a.py").write_text("def test_a():\n    assert False, 'planted'\n")
    g = gate(py_repo)
    assert g.returncode == 1, g.stdout + g.stderr
    assert "breach          tests" in g.stdout and "exited 1" in g.stdout and "planted" in g.stdout
    bad = run_module("sdlc.gate", str(py_repo), "--test-command", "python -c 'import sys; sys.exit(3)'",
                     cwd=py_repo)
    assert bad.returncode == 1 and "exited 3" in bad.stdout
    missing = run_module("sdlc.gate", str(py_repo), "--test-command", "no-such-runner-xyz --all", cwd=py_repo)
    assert missing.returncode == 2 and "cannot-measure  tests" in missing.stdout and "not found" in missing.stdout


def test_gate_reads_zero_collected_tests_as_cannot_measure(py_repo):
    run_adopt(py_repo, "--yes")
    (py_repo / "tests/test_a.py").write_text("# no tests here\n")
    g = gate(py_repo)
    assert g.returncode == 2, g.stdout + g.stderr
    assert "collected no tests" in g.stdout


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
    assert cp.returncode == 1, cp.stdout  # written, and the doctor reads breach: a proposal waits
    assert (r / "AGENTS.md").read_text() == "# mine\n"
    assert (r / "CLAUDE.md").read_text() == "house notes\n"
    assert "rule:uplink" in (r / "AGENTS.md.sdlc-proposed").read_text()
    assert (r / "CLAUDE.md.sdlc-proposed").read_text().startswith("house notes\n\nRead AGENTS.md")
    g = gate(r)
    assert g.returncode == 1 and "breach          proposed" in g.stdout and "rule_anchors" in g.stdout
    assert run_adopt(r, "--yes").stdout.count("nothing to write") == 1  # idempotent here too
    # the boot-size floor is never seeded from a page a person has not merged yet
    base = json.loads((r / ".sdlc/ratchet.json").read_text())
    assert "boot_bytes" not in base["classes"]
    assert "not seeded or tightened while AGENTS.md.sdlc-proposed" in cp.stdout


def test_a_token_in_the_remote_url_never_reaches_a_file(tmp_path):
    r = make_repo(tmp_path / "tok", {"pytest.ini": "[pytest]\n", "tests/test_a.py": "def test_a():\n    pass\n"},
                  remote="https://user:TOKEN123secret@host.example/x.git?private=QUERYSECRET#frag")
    cp = run_adopt(r, "--yes")
    assert cp.returncode == 0, cp.stdout + cp.stderr
    for rel in ("AGENTS.md", ".sdlc/edition.json", ".sdlc/overlay.yaml", ".sdlc/ratchet.json"):
        text = (r / rel).read_text()
        assert "TOKEN123secret" not in text and "QUERYSECRET" not in text and "user:" not in text, rel
    assert "TOKEN123secret" not in cp.stdout and "QUERYSECRET" not in cp.stdout
    assert "`https://host.example/x.git`" in (r / "AGENTS.md").read_text()
    rec = json.loads((r / ".sdlc/edition.json").read_text())
    assert rec["inferred"]["remote"]["value"] == "https://host.example/x.git"
    assert "credentials removed" in rec["inferred"]["remote"]["source"]


def _strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)


def test_edition_record_never_embeds_an_absolute_path(tmp_path):
    upstream = make_repo(tmp_path / "upstream-copy", {"README.md": "# u\n"}, remote=None)
    r = make_repo(tmp_path / "abs", {"pytest.ini": "[pytest]\n"}, remote=str(upstream))
    git(r, "remote", "add", "mirror", str(upstream))
    run_adopt(r, "--yes")
    text = (r / ".sdlc/edition.json").read_text()
    for root in {str(tmp_path), str(tmp_path.resolve())}:
        assert root not in text
    rec = json.loads(text)
    assert rec["inferred"]["project_root"]["value"] == "."
    assert rec["inferred"]["remote"]["value"] == "origin"  # a local-path remote is kept by name only
    assert not [s for s in _strings(rec) if s.startswith("/") or "/Users/" in s or "/home/" in s or "/tmp/" in s]
    assert str(upstream) not in (r / "AGENTS.md").read_text()


def test_starter_overlay_names_the_project_not_the_kit(py_repo):
    run_adopt(py_repo, "--yes")
    first = (py_repo / ".sdlc/overlay.yaml").read_text().splitlines()[0]
    assert first.startswith("# House rules for widget.") and "ai-native-sdlc" not in first


def test_doctor_reads_an_edition_record_with_no_files_as_cannot_measure(py_repo):
    run_adopt(py_repo, "--yes")
    p = py_repo / ".sdlc/edition.json"
    rec = json.loads(p.read_text())
    rec["files"] = {}
    p.write_text(json.dumps(rec))
    d = run_module("sdlc.doctor", str(py_repo), cwd=py_repo)
    assert d.returncode == 2 and "cannot-measure  edition" in d.stdout and "lists no files" in d.stdout


def test_doctor_on_a_missing_target_is_never_clear(tmp_path):
    from sdlc import doctor
    from sdlc.gate import CANNOT, CLEAR, verdict
    readings = {r.check: r for r in doctor.run(tmp_path / "nope")}
    assert readings["proposed"].state == CANNOT
    assert CLEAR not in {r.state for r in readings.values()}
    assert verdict(list(readings.values()))[0] == CANNOT


def test_ratchet_update_refuses_to_reseed_over_a_file_it_cannot_read(py_repo):
    run_adopt(py_repo, "--yes")
    p = py_repo / ".sdlc/ratchet.json"
    for bad in ("{ not json", json.dumps({"schema": "someone.else.v9", "classes": {}})):
        p.write_text(bad)
        cp = run_module("sdlc.ratchet", str(py_repo), "--update", cwd=py_repo)
        assert cp.returncode == 2 and cp.stdout.startswith("cannot-measure") and "refuses" in cp.stdout
        assert p.read_text() == bad  # the user's file is untouched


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
