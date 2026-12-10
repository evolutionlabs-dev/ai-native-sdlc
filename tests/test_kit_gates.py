"""Tests for the kit's own gates (scripts/kit_check.py) and release builder
(scripts/build_dist.py).

A gate that cannot fail is worse than none, so every check is shown three
ways on a small synthetic kit tree: CLEAR on the good tree, BREACH once a
defect is planted, and CANNOT-MEASURE (never CLEAR) once an input is
removed. The real tree is checked too, but tonight's tree may be red, so
that test asserts only that the checker runs and reports in three states.

Retired words and the scrub canary are built from pieces in this file so
the file itself passes the checks it tests.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
KIT_CHECK = SCRIPTS / "kit_check.py"
BUILD_DIST = SCRIPTS / "build_dist.py"
SCRUB_LIST = SCRIPTS / "scrub_terms.sha256"

RETIRED = "quarter" + "back"
RETIRED_SHORT = "sub-" + "QB"
CANARY = "zq-leak-" + "canary-0x5eed"
OPEN, CLOSE = "{" + "{", "}" + "}"
ROUTINES = ["lane", "morning", "end-of-day", "manager-pre-push-review", "ship-and-verify", "coordinator", "succession"]
EM = chr(0x2014)
STATES = {"CLEAR", "BREACH", "CANNOT-MEASURE", "INFO"}


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


kit_check = _load("kit_check_under_test", KIT_CHECK)
build_dist = _load("build_dist_under_test", BUILD_DIST)


def ph(name: str) -> str:
    return OPEN + name + CLOSE


def write(root: Path, rel: str, text: str) -> Path:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def make_good_tree(root: Path, scrub_list: Path | None = SCRUB_LIST, with_dist: bool = True) -> Path:
    write(root, "VERSION", "3.0.0\n")
    write(root, "README.md",
          "# Kit\n\n**Version 3.0.0.** See [the changelog](CHANGELOG.md).\n\n"
          "It ships seven routines. Start with [getting started](docs/getting-started.md).\n"
          "Fill each `" + ph("DEFAULT_BRANCH") + "` before use.\n"
          "Upstream: <https://example.org/kit> and [site](https://example.org).\n")
    write(root, "CHANGELOG.md",
          "# Changelog\n\n## 3.0.0\n\nRenamed the old seat to coordinator.\n\n"
          "## 2.0.0\n\nAdded the " + RETIRED + " charter.\n\n## 1.0.0\n\nFirst " + RETIRED_SHORT + ".\n")
    write(root, "CONTRIBUTING.md", "# Contributing\n\nKeep a placeholder as `" + ph("PLACEHOLDER") + "`.\n")
    write(root, "LICENSE-MIT.txt", "MIT License\n\nCopyright (c) 2026 Example Holder\n")
    write(root, "LICENSE-DECISION.md", "# Licence\n\nMIT.\n")
    write(root, "AGENTS.md", "# Brief for this repo\n\nRun the gates.\n")
    write(root, "adopt.py", "TEMPLATE_KEYS = ['" + ph("DEFAULT_BRANCH") + "']\n")
    write(root, "install.sh", "#!/usr/bin/env bash\necho install\n")
    write(root, "sdlc/__init__.py", "")
    write(root, "templates/CLAUDE.md", "Read [AGENTS.md](AGENTS.md).\n")
    write(root, "templates/AGENTS.md",
          "# Project brief\n\n## How to read this file\n\nTop down.\n\n"
          "## Memory lives outside the worker\n\n**Layer:** invariant\n\nWhy: the worker forgets.\n\n"
          "## Push on green\n**Layer:** contract\n\nPush to " + ph("DEFAULT_BRANCH") + " when green.\n\n"
          "## The turn is the bill\n\n**Layer:** capability (re-measure each model generation)\n\nWhy: cost.\n\n"
          "## Closing Note\n\nDone.\n")
    for r in ROUTINES:
        write(root, f"templates/.claude/commands/{r}.md", f"# {r}\n\nWork on " + ph("DEFAULT_BRANCH") + ".\n")
    write(root, "docs/getting-started.md",
          "# Getting started\n\nThe kit has seven routines.\n\n"
          "| Placeholder | Meaning |\n|---|---|\n| `" + ph("DEFAULT_BRANCH") + "` | your main branch |\n\n"
          "Back to the [README](../README.md#kit).\n\nSee [first memory surface](first-memory-surface.md).\n")
    write(root, "docs/first-memory-surface.md", "# First memory surface\n\nUse issues. " + EM + " One dash, for the count.\n")
    if scrub_list is not None:
        (root / "scripts").mkdir(parents=True, exist_ok=True)
        shutil.copy(scrub_list, root / "scripts" / "scrub_terms.sha256")
    if with_dist:
        build_dist.build(root, root / "dist")
    return root


def statuses(root: Path, only: list[str] | None = None) -> dict[str, str]:
    return {r.name: r.status for r in kit_check.run_checks(root, only)}


def result(root: Path, name: str):
    (r,) = kit_check.run_checks(root, [name])
    return r


def run_cli(root: Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(KIT_CHECK), "--root", str(root), *extra],
                          capture_output=True, text=True, timeout=120)


@pytest.fixture
def good(tmp_path: Path) -> Path:
    return make_good_tree(tmp_path / "kit")


# ------------------------------------------------------------- (a) real tree

def test_real_tree_runs_and_reports_three_states():
    proc = run_cli(REPO, "--json")
    assert proc.returncode in (0, 1), proc.stderr
    results = json.loads(proc.stdout)
    names = [r["name"] for r in results]
    assert names == list(kit_check.CHECKS)
    for r in results:
        assert r["status"] in STATES
        assert r["reason"]
    worst = {r["status"] for r in results}
    assert proc.returncode == (1 if worst & {"BREACH", "CANNOT-MEASURE"} else 0)


def test_real_tree_text_output_has_a_line_per_check():
    proc = run_cli(REPO, "--quiet")
    for name in kit_check.CHECKS:
        assert any(line.split()[1:2] == [name] for line in proc.stdout.splitlines() if line.strip()), name
    assert "kit_check:" in proc.stdout


def test_real_scrub_list_is_hashes_only_and_holds_the_canary():
    lines = [l.strip() for l in SCRUB_LIST.read_text(encoding="utf-8").splitlines()]
    entries = [l for l in lines if l and not l.startswith("#")]
    assert len(entries) >= 30
    assert all(len(e) == 64 and all(c in "0123456789abcdef" for c in e) for e in entries)
    assert hashlib.sha256(CANARY.encode()).hexdigest() in entries


# ------------------------------------------------------------- good tree is clear

def test_good_tree_is_clear_and_exits_zero(good: Path):
    st = statuses(good)
    assert st.pop("em-dash") == "INFO"
    assert set(st.values()) == {"CLEAR"}, st
    proc = run_cli(good)
    assert proc.returncode == 0, proc.stdout


def test_changelog_history_may_keep_retired_words(good: Path):
    assert result(good, "vocabulary").status == "CLEAR"


def test_external_links_are_listed_not_fetched(good: Path):
    r = result(good, "links")
    assert r.status == "CLEAR"
    assert any("https://example.org" in d for d in r.details)


# ------------------------------------------------------------- (b) each check can fail

def test_version_mismatch_breaches(good: Path):
    p = good / "README.md"
    p.write_text(p.read_text().replace("Version 3.0.0", "Version 2.9.0"))
    r = result(good, "version")
    assert r.status == "BREACH"
    assert any("2.9.0" in d for d in r.details)


def test_changelog_top_heading_mismatch_breaches(good: Path):
    p = good / "CHANGELOG.md"
    p.write_text(p.read_text().replace("## 3.0.0", "## 3.1.0", 1))
    assert result(good, "version").status == "BREACH"


def test_old_dist_file_breaches_and_is_named(good: Path):
    write(good, "dist/ai-native-sdlc-2.0.0.zip", "old")
    r = result(good, "version")
    assert r.status == "BREACH"
    assert any("2.0.0" in d and "git rm" in d for d in r.details)


def test_tampered_zip_fails_its_checksum(good: Path):
    z = good / "dist" / "ai-native-sdlc-3.0.0.zip"
    z.write_bytes(z.read_bytes() + b"x")
    r = result(good, "version")
    assert r.status == "BREACH"
    assert any("SHA256SUMS does not match" in d for d in r.details)


def test_missing_layer_line_breaches(good: Path):
    p = good / "templates" / "AGENTS.md"
    p.write_text(p.read_text().replace("**Layer:** contract\n", ""))
    r = result(good, "layers")
    assert r.status == "BREACH"
    assert any("Push on green" in d for d in r.details)


def test_unknown_layer_value_breaches(good: Path):
    p = good / "templates" / "AGENTS.md"
    p.write_text(p.read_text().replace("**Layer:** contract", "**Layer:** preference"))
    assert result(good, "layers").status == "BREACH"


def test_layer_too_far_below_heading_breaches(good: Path):
    p = good / "templates" / "AGENTS.md"
    p.write_text(p.read_text().replace("## Push on green\n**Layer:** contract",
                                       "## Push on green\n\na\n\nb\n\n**Layer:** contract"))
    assert result(good, "layers").status == "BREACH"


def test_undocumented_placeholder_breaches(good: Path):
    write(good, "templates/.claude/commands/lane.md", "# lane\n\nRun " + ph("NEW_GATE_CMD") + ".\n")
    r = result(good, "placeholders")
    assert r.status == "BREACH"
    assert any("NEW_GATE_CMD" in d for d in r.details)


def test_stray_placeholder_outside_templates_breaches(good: Path):
    write(good, "LICENSE-MIT.txt", "Copyright (c) 2026 " + ph("COPYRIGHT_HOLDER") + "\n")
    r = result(good, "placeholders")
    assert r.status == "BREACH"
    assert any(d.startswith("LICENSE-MIT.txt:1") for d in r.details)


def test_readme_placeholder_outside_code_breaches(good: Path):
    p = good / "README.md"
    p.write_text(p.read_text() + "\nWelcome to " + ph("PROJECT_NAME") + ".\n")
    assert result(good, "placeholders").status == "BREACH"


def test_broken_relative_link_breaches(good: Path):
    p = good / "docs" / "getting-started.md"
    p.write_text(p.read_text() + "\nSee [layers](layers.md).\n")
    r = result(good, "links")
    assert r.status == "BREACH"
    assert any("layers.md" in d for d in r.details)


@pytest.mark.parametrize("word", [RETIRED, RETIRED.upper(), "sub-" + "qb", "Sub " + RETIRED, RETIRED_SHORT])
def test_retired_vocabulary_breaches(good: Path, word: str):
    write(good, "docs/running-a-fleet.md", f"# Fleet\n\nThe {word} pushes.\n")
    r = result(good, "vocabulary")
    assert r.status == "BREACH"
    assert any(d.startswith("docs/running-a-fleet.md:3") for d in r.details)


def test_retired_vocabulary_in_current_changelog_section_breaches(good: Path):
    p = good / "CHANGELOG.md"
    p.write_text(p.read_text().replace("Renamed the old seat", "Renamed the " + RETIRED))
    assert result(good, "vocabulary").status == "BREACH"


def test_allow_marker_exempts_one_line_only(good: Path):
    mark = "kit-check: " + "allow-retired-term"
    write(good, "sdlc/migrate.py", "OLD = 'sub-" + "qb.md'  # " + mark + "\n")
    r = result(good, "vocabulary")
    assert r.status == "CLEAR"
    assert "allow marker" in r.reason
    write(good, "sdlc/migrate.py", "OLD = 'sub-" + "qb.md'  # " + mark + "\nNEW = 'sub-" + "qb'\n")
    r = result(good, "vocabulary")
    assert r.status == "BREACH"
    assert [d.split(":")[0:2] for d in r.details] == [["sdlc/migrate.py", "2"]]


def test_toolchain_template_folder_may_hold_placeholders(good: Path):
    write(good, "sdlc/templates/AGENTS.md.tmpl", "Branch: " + ph("DEFAULT_BRANCH") + "\n")
    write(good, "tests/fixtures/repo/README.md", "Name: " + ph("PROJECT_NAME") + "\n")
    assert result(good, "placeholders").status == "CLEAR"


def test_retired_vocabulary_in_a_file_name_breaches(good: Path):
    write(good, "templates/.claude/commands/sub-" + "qb.md", "# old\n")
    assert result(good, "vocabulary").status == "BREACH"


def test_missing_routine_breaches(good: Path):
    (good / "templates" / ".claude" / "commands" / "succession.md").unlink()
    r = result(good, "routines")
    assert r.status == "BREACH"
    assert any("succession.md" in d for d in r.details)


def test_leftover_routine_file_breaches(good: Path):
    write(good, "templates/.claude/commands/old-seat.md", "# old\n")
    assert result(good, "routines").status == "BREACH"


def test_routine_count_disagreement_breaches(good: Path):
    p = good / "README.md"
    p.write_text(p.read_text().replace("seven routines", "six routines"))
    r = result(good, "routines")
    assert r.status == "BREACH"
    assert any("README.md names 6" in d for d in r.details)


def test_seeded_leak_canary_breaches(good: Path):
    write(good, "docs/running-a-fleet.md", f"# Fleet\n\nline two\nthis line carries {CANARY} here\n")
    proc = run_cli(good, "--only", "scrub")
    assert proc.returncode == 1
    assert proc.stdout.startswith("BREACH")
    assert "docs/running-a-fleet.md:4" in proc.stdout
    assert CANARY not in proc.stdout  # hits never print the term


def test_planted_never_public_phrase_breaches_without_printing_it(tmp_path: Path):
    # A synthetic private list, so no real term appears in this public file.
    secret = "Widget" + "corp Internal Desk"
    lst = tmp_path / "terms.sha256"
    lst.write_text("# test list\n" + "\n".join(
        hashlib.sha256(t.encode()).hexdigest()
        for t in ("widget" + "corp internal desk", "widget" + "corp-ledger.py", CANARY)) + "\n")
    root = make_good_tree(tmp_path / "kit", scrub_list=lst)
    assert result(root, "scrub").status == "CLEAR"
    # The phrase spans a line break and uses other punctuation: still caught.
    write(root, "docs/running-a-fleet.md", "# Fleet\n\nWe met the " + secret.replace(" Desk", "\nDesk") + " team.\n")
    write(root, "sdlc/tool.py", "PATH = 'tools/" + "widget" + "corp-ledger.py'\n")
    r = result(root, "scrub")
    assert r.status == "BREACH"
    assert any(d.startswith("docs/running-a-fleet.md:3") for d in r.details)
    assert any(d.startswith("sdlc/tool.py:1") for d in r.details)
    assert not any("widget" in d.lower() for d in r.details)


def test_private_extra_list_is_added_and_a_missing_one_is_cannot_measure(good: Path, tmp_path: Path, monkeypatch):
    extra = tmp_path / "private.sha256"
    extra.write_text(hashlib.sha256(("acme" + "-vendor").encode()).hexdigest() + "\n")
    write(good, "docs/running-a-fleet.md", "# Fleet\n\nWe host on " + "acme" + "-vendor.\n")
    monkeypatch.delenv("KIT_SCRUB_TERMS_EXTRA", raising=False)
    assert result(good, "scrub").status == "CLEAR"
    monkeypatch.setenv("KIT_SCRUB_TERMS_EXTRA", str(extra))
    r = result(good, "scrub")
    assert r.status == "BREACH"
    assert any(d.startswith("docs/running-a-fleet.md:3") for d in r.details)
    proc = run_cli(good, "--only", "scrub", "--scrub-extra", str(tmp_path / "absent.sha256"))
    assert proc.returncode == 1
    assert proc.stdout.startswith("CANNOT-MEASURE")


def test_scrub_reads_inside_the_release_zip(good: Path):
    write(good, "docs/running-a-fleet.md", f"# Fleet\n\n{CANARY}\n")
    build_dist.build(good, good / "dist")
    (good / "docs" / "running-a-fleet.md").unlink()
    r = result(good, "scrub")
    assert r.status == "BREACH"
    assert any("!ai-native-sdlc-3.0.0/docs/running-a-fleet.md" in d for d in r.details)


def test_em_dash_is_counted_but_never_breaches(good: Path):
    write(good, "docs/layers.md", "# Layers\n\n" + ("a " + EM + " b\n") * 50)
    r = result(good, "em-dash")
    assert r.status == "INFO"
    assert any("docs/layers.md" in d and "50" in d for d in r.details)
    assert run_cli(good).returncode == 0


def test_planting_in_a_copy_of_the_real_tree_is_caught(tmp_path: Path):
    copy = tmp_path / "real"
    shutil.copytree(REPO, copy, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"))
    write(copy, "docs/planted-defect.md", f"# Planted\n\nThe {RETIRED} saw {CANARY}.\nSee [x](no-such-file.md).\n")
    res = {r.name: r for r in kit_check.run_checks(copy)}
    for name, needle in (("vocabulary", "docs/planted-defect.md:3"),
                         ("scrub", "docs/planted-defect.md:3"),
                         ("links", "docs/planted-defect.md:4")):
        assert res[name].status == "BREACH", name
        assert any(d.startswith(needle) for d in res[name].details), name


# ------------------------------------------------------------- (c) missing input is never clear

@pytest.mark.parametrize("check, remove", [
    ("version", "VERSION"),
    ("layers", "templates/AGENTS.md"),
    ("placeholders", "docs/getting-started.md"),
    ("placeholders", "templates"),
    ("routines", "templates/.claude/commands"),
    ("scrub", "scripts/scrub_terms.sha256"),
])
def test_missing_input_is_cannot_measure(good: Path, check: str, remove: str):
    target = good / remove
    shutil.rmtree(target) if target.is_dir() else target.unlink()
    r = result(good, check)
    assert r.status == "CANNOT-MEASURE", (check, r)


@pytest.mark.parametrize("remove", ["README.md", "CHANGELOG.md", "dist"])
def test_missing_version_source_is_cannot_measure(good: Path, remove: str):
    target = good / remove
    shutil.rmtree(target) if target.is_dir() else target.unlink()
    assert result(good, "version").status == "CANNOT-MEASURE"


def test_routine_count_absent_is_cannot_measure(good: Path):
    p = good / "docs" / "getting-started.md"
    p.write_text(p.read_text().replace("The kit has seven routines.", "The kit has routines."))
    assert result(good, "routines").status == "CANNOT-MEASURE"


def test_template_without_rule_headings_is_cannot_measure(good: Path):
    write(good, "templates/AGENTS.md", "# Brief\n\n## Closing Note\n\nNothing else.\n")
    assert result(good, "layers").status == "CANNOT-MEASURE"


def test_scrub_list_without_canary_is_cannot_measure(good: Path):
    write(good, "scripts/scrub_terms.sha256", hashlib.sha256(b"something else").hexdigest() + "\n")
    assert result(good, "scrub").status == "CANNOT-MEASURE"


def test_empty_tree_is_never_clear(tmp_path: Path):
    st = statuses(tmp_path)
    st.pop("em-dash")
    assert "CLEAR" not in st.values(), st


def test_cannot_measure_fails_the_run_unless_allowed(good: Path):
    (good / "VERSION").unlink()
    assert run_cli(good, "--only", "version").returncode == 1
    assert run_cli(good, "--only", "version", "--allow-cannot-measure").returncode == 0


def test_allow_cannot_measure_does_not_hide_a_breach(good: Path):
    p = good / "README.md"
    p.write_text(p.read_text().replace("Version 3.0.0", "Version 2.9.0"))
    assert run_cli(good, "--allow-cannot-measure").returncode == 1


# ------------------------------------------------------------- build_dist

def test_build_is_byte_identical_twice(tmp_path: Path):
    root = make_good_tree(tmp_path / "kit", with_dist=False)
    z1, s1, _ = build_dist.build(root, tmp_path / "out1")
    z2, s2, _ = build_dist.build(root, tmp_path / "out2")
    assert z1.read_bytes() == z2.read_bytes()
    assert s1.read_bytes() == s2.read_bytes()
    first = z1.read_bytes()
    build_dist.build(root, tmp_path / "out1")
    assert z1.read_bytes() == first


def test_build_layout_is_sorted_fixed_and_scoped(tmp_path: Path):
    root = make_good_tree(tmp_path / "kit", with_dist=False)
    write(root, "scripts/private-helper.py", "x = 1\n")
    write(root, "tests/test_x.py", "def test(): pass\n")
    write(root, "sdlc/__pycache__/x.pyc", "junk")
    write(root, "docs/.DS_Store", "junk")
    z, sums, files = build_dist.build(root, tmp_path / "out")
    assert z.name == "ai-native-sdlc-3.0.0.zip"
    with zipfile.ZipFile(z) as zf:
        infos = zf.infolist()
    names = [i.filename for i in infos]
    assert names == sorted(names)
    assert all(n.startswith("ai-native-sdlc-3.0.0/") for n in names)
    rels = {n.split("/", 1)[1] for n in names}
    assert {"VERSION", "README.md", "AGENTS.md", "adopt.py", "install.sh", "templates/AGENTS.md",
            "templates/.claude/commands/succession.md", "docs/getting-started.md", "sdlc/__init__.py"} <= rels
    assert not any(r.startswith(("scripts/", "tests/", "dist/")) or r.endswith((".pyc", ".DS_Store")) for r in rels)
    for i in infos:
        assert i.date_time == (2026, 12, 10, 0, 0, 0)
        mode = (i.external_attr >> 16) & 0o777
        assert mode == (0o755 if i.filename.endswith(".sh") else 0o644)
    digest = hashlib.sha256(z.read_bytes()).hexdigest()
    assert sums.read_text() == f"{digest}  ai-native-sdlc-3.0.0.zip\n"


def test_build_never_deletes_old_dist_files(tmp_path: Path):
    root = make_good_tree(tmp_path / "kit", with_dist=False)
    old = write(root, "dist/Old Kit v2.0.0.zip", "old release")
    proc = subprocess.run([sys.executable, str(BUILD_DIST), "--root", str(root)],
                          capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stderr
    assert old.read_text() == "old release"
    assert "git rm" in proc.stdout


def test_build_check_passes_when_current_and_fails_when_stale(tmp_path: Path):
    root = make_good_tree(tmp_path / "kit")
    cmd = [sys.executable, str(BUILD_DIST), "--root", str(root), "--check"]
    assert subprocess.run(cmd, capture_output=True, text=True).returncode == 0
    p = root / "docs" / "getting-started.md"
    p.write_text(p.read_text() + "\nOne more line.\n")
    proc = subprocess.run(cmd, capture_output=True, text=True)
    assert proc.returncode == 1
    assert "differs" in proc.stdout


def test_build_check_fails_when_dist_missing(tmp_path: Path):
    root = make_good_tree(tmp_path / "kit", with_dist=False)
    proc = subprocess.run([sys.executable, str(BUILD_DIST), "--root", str(root), "--check"],
                          capture_output=True, text=True)
    assert proc.returncode == 1
    assert "not committed" in proc.stdout


def test_build_refuses_without_version(tmp_path: Path):
    root = make_good_tree(tmp_path / "kit", with_dist=False)
    (root / "VERSION").unlink()
    with pytest.raises(SystemExit):
        build_dist.build(root, tmp_path / "out")
