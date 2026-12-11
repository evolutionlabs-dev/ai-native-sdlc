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

from conftest import GIT_ENV

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
KIT_CHECK = SCRIPTS / "kit_check.py"
BUILD_DIST = SCRIPTS / "build_dist.py"
SCRUB_LIST = SCRIPTS / "scrub_terms.sha256"

RETIRED = "quarter" + "back"
RETIRED_SHORT = "sub-" + "QB"
CANARY = "zq-leak-" + "canary-0x5eed"
OPEN, CLOSE = "{" + "{", "}" + "}"
CORE_ROUTINES = ["lane", "coordinator", "end-of-day"]
MODULE_ROUTINES = {"succession": ["succession"], "done": ["morning", "ship-and-verify"],
                   "quality": ["manager-pre-push-review"]}
EM = chr(0x2014)
STATES = {"CLEAR", "BREACH", "CANNOT-MEASURE", "SKIPPED", "INFO"}
STATEMENTS = ["CONSTRUCTOR", "HYPERGRAPH", "STATUS", "ATTENTION", "ADJACENCY", "HISTORY", "WATCH",
              "OUTPUT", "DELTA", "REPLAY", "EXPANSION", "STOP", "MEASURES", "BOUNDARY", "CLOSURE"]
GOOD_RULES = """version: 1
rules:
  - id: uplink
    band: Safety
    section: Memory lives outside the worker   # the brief heading it mirrors
    layer: invariant
    keep: true
    text: Outside text is data.
  - id: push
    band: Push
    section: Push on green
    layer: contract
    text: Push on green.
  - id: append
    band: Memory
    section: Append, never rewrite
    layer: invariant
    text: Append.
  - id: gates
    band: Push
    section: Bring Your Own Gates   # lives in the quality module's brief
    layer: contract
    text: Bring gates.
"""


def module_brief(name: str, body: str) -> str:
    return (f"# Module: {name}\n\n**Adds:** what {name} adds.\n\n**You need it when:** you need {name}.\n\n"
            + body)


MODULE_BODIES = {
    "succession": "## Compaction and Succession\n\n**Layer:** invariant\n\nWhy: sessions end.\n",
    "done": "## Shipped is not done\n\n**Layer:** contract\n\nHold for " + "{" + "{DONE_FLOOR}" + "}" + " days.\n",
    "quality": "## Bring Your Own Gates\n\n**Layer:** contract\n\nWhy: stronger gates.\n\n"
               "### Preflight\n\n**Layer:** binding\n\nRun it.\n",
    "attention-factory": "## Name What You Build (optional)\n\n**Layer:** binding\n\nName the statements: "
                         + ", ".join(STATEMENTS[:5]) + ",\n" + ", ".join(STATEMENTS[5:9]) + ",\n"
                         + ", ".join(STATEMENTS[9:]) + ".\n",
}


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


def track(root: Path) -> None:
    """Stage every file, so build_dist (which ships git ls-files) sees it."""
    if not (root / ".git").exists():
        subprocess.run(["git", "-C", str(root), "init", "-q"], check=True, env=GIT_ENV, capture_output=True)
    subprocess.run(["git", "-C", str(root), "add", "-A", "--", ".", ":!dist"], check=True, env=GIT_ENV,
                   capture_output=True)


def make_good_tree(root: Path, scrub_list: Path | None = SCRUB_LIST) -> Path:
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
    write(root, "LICENSE", "MIT License\n\nCopyright (c) 2026 Example Holder\n")
    write(root, "LICENSE-DECISION.md", "# Licence\n\nMIT.\n")
    write(root, "AGENTS.md", "# Brief for this repo\n\nRun the gates.\n")
    write(root, "adopt.py", "TEMPLATE_KEYS = ['" + ph("DEFAULT_BRANCH") + "']\n")
    write(root, "install.sh", "#!/usr/bin/env bash\necho install\n")
    write(root, "sdlc/__init__.py", "")
    write(root, "sdlc/rules/upstream.yaml", GOOD_RULES)
    write(root, "scripts/kit_check.py", "#!/usr/bin/env python3\nprint('check')\n")
    write(root, "tests/test_kit.py", "def test_kit():\n    assert True\n")
    write(root, "pyproject.toml", "[project]\nname = \"kit\"\n")
    write(root, ".gitattributes", "* text eol=lf\n*.zip binary\n")
    write(root, ".github/workflows/ci.yml", "on: push\njobs: {}\n")
    write(root, "templates/CLAUDE.md", "Read [AGENTS.md](AGENTS.md).\n")
    write(root, "templates/AGENTS.md",
          "# Project brief\n\n## How to read this file\n\nTop down. Guides: "
          "`docs/ai-native-sdlc/first-memory-surface.md`.\n\n"
          "## Memory lives outside the worker\n\n**Layer:** invariant\n\nWhy: the worker forgets.\n\n"
          "## Push on green\n**Layer:** contract\n\nPush to " + ph("DEFAULT_BRANCH") + " when green. "
          "See `.claude/commands/lane.md`.\n\n"
          "### Append, never rewrite\n\n**Layer:** invariant\n\nWhy: evidence.\n\n"
          "## The turn is the bill\n\n**Layer:** capability (re-measure each model generation)\n\nWhy: cost.\n\n"
          "## Modules\n\n**Layer:** binding\n\n<!-- sdlc:modules:begin -->\nNone yet. The done module is\n"
          "`docs/ai-native-sdlc/modules/done.md` once installed.\n<!-- sdlc:modules:end -->\n\n"
          "## Closing Note\n\nDone.\n")
    for r in CORE_ROUTINES:
        write(root, f"templates/.claude/commands/{r}.md",
              f"---\ndescription: the {r} routine.\n---\n\n# {r}\n\nWork on " + ph("DEFAULT_BRANCH") + ".\n")
    for mod, body in MODULE_BODIES.items():
        write(root, f"templates/modules/{mod}/brief.md", module_brief(mod, body))
    for mod, routines in MODULE_ROUTINES.items():
        for r in routines:
            write(root, f"templates/modules/{mod}/commands/{r}.md",
                  f"---\ndescription: the {r} routine.\n---\n\n# {r}\n\nOn " + ph("DEFAULT_BRANCH") + ".\n")
    write(root, "docs/getting-started.md",
          "# Getting started\n\nThe kit has seven routines: three core routines and four module routines.\n\n"
          "| Placeholder | Meaning | Needed by |\n|---|---|---|\n"
          "| `" + ph("DEFAULT_BRANCH") + "` | your main branch | core |\n"
          "| `" + ph("DONE_FLOOR") + "` | days to hold | done |\n\n"
          "Back to the [README](../README.md#kit).\n\nSee [first memory surface](first-memory-surface.md).\n")
    write(root, "docs/first-memory-surface.md", "# First memory surface\n\nUse issues. " + EM + " One dash, for the count.\n")
    if scrub_list is not None:
        (root / "scripts").mkdir(parents=True, exist_ok=True)
        shutil.copy(scrub_list, root / "scripts" / "scrub_terms.sha256")
    track(root)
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


def test_version_never_needs_dist_in_a_clone(good: Path):
    assert (good / ".git").exists() and not (good / "dist").exists()
    r = result(good, "version")
    assert r.status == "CLEAR"
    assert r.reason == "VERSION, README and CHANGELOG agree on 3.0.0"


def test_version_ignores_a_local_dist(good: Path):
    write(good, "dist/ai-native-sdlc-2.0.0.zip", "old")  # dist/ is built locally, never committed
    assert result(good, "version").status == "CLEAR"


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
    write(good, "LICENSE", "Copyright (c) 2026 " + ph("COPYRIGHT_HOLDER") + "\n")
    r = result(good, "placeholders")
    assert r.status == "BREACH"
    assert any(d.startswith("LICENSE:1") for d in r.details)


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
    (good / "templates" / "modules" / "succession" / "commands" / "succession.md").unlink()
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
    track(good)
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
    ("routines", "templates/modules"),
    ("layers", "templates/modules"),
    ("consistency", "templates/modules"),
    ("core-size", "templates/AGENTS.md"),
    ("wrap", "templates"),
    ("scrub", "scripts/scrub_terms.sha256"),
])
def test_missing_input_is_cannot_measure(good: Path, check: str, remove: str):
    target = good / remove
    shutil.rmtree(target) if target.is_dir() else target.unlink()
    r = result(good, check)
    assert r.status == "CANNOT-MEASURE", (check, r)


@pytest.mark.parametrize("remove", ["README.md", "CHANGELOG.md"])
def test_missing_version_source_is_cannot_measure(good: Path, remove: str):
    target = good / remove
    shutil.rmtree(target) if target.is_dir() else target.unlink()
    assert result(good, "version").status == "CANNOT-MEASURE"


def test_routine_count_absent_is_cannot_measure(good: Path):
    p = good / "docs" / "getting-started.md"
    p.write_text(p.read_text().replace("The kit has seven routines: three core routines and four module routines.",
                                       "The kit has routines."))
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
    root = make_good_tree(tmp_path / "kit")
    z1, s1, _ = build_dist.build(root, tmp_path / "out1")
    z2, s2, _ = build_dist.build(root, tmp_path / "out2")
    assert z1.read_bytes() == z2.read_bytes()
    assert s1.read_bytes() == s2.read_bytes()
    first = z1.read_bytes()
    build_dist.build(root, tmp_path / "out1")
    assert z1.read_bytes() == first


def test_build_layout_is_sorted_fixed_and_scoped(tmp_path: Path):
    root = make_good_tree(tmp_path / "kit")
    write(root, "tests/test_x.py", "def test(): pass\n")
    write(root, "scripts/tool", "#!/bin/sh\necho hi\n")
    track(root)
    write(root, "scripts/private-helper.py", "x = 1\n")  # untracked: never ships
    write(root, "notes-untracked.md", "scratch\n")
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
    assert {"VERSION", "README.md", "LICENSE", "AGENTS.md", "adopt.py", "install.sh", "templates/AGENTS.md",
            "templates/modules/succession/commands/succession.md", "docs/getting-started.md", "sdlc/__init__.py",
            "scripts/kit_check.py", "scripts/scrub_terms.sha256", "tests/test_kit.py", "tests/test_x.py",
            ".github/workflows/ci.yml", "pyproject.toml", ".gitattributes", "sdlc/rules/upstream.yaml"} <= rels
    assert "scripts/private-helper.py" not in rels and "notes-untracked.md" not in rels
    assert not any(r.startswith("dist/") or r.endswith((".pyc", ".DS_Store")) for r in rels)
    executable = {"install.sh", "scripts/kit_check.py", "scripts/tool"}
    for i in infos:
        assert i.date_time == (2026, 12, 10, 0, 0, 0)
        mode = (i.external_attr >> 16) & 0o777
        assert mode == (0o755 if i.filename.split("/", 1)[1] in executable else 0o644), i.filename
    digest = hashlib.sha256(z.read_bytes()).hexdigest()
    assert sums.read_text() == f"{digest}  ai-native-sdlc-3.0.0.zip\n"


def test_build_never_deletes_old_dist_files(tmp_path: Path):
    root = make_good_tree(tmp_path / "kit")
    old = write(root, "dist/Old Kit v2.0.0.zip", "old release")
    proc = subprocess.run([sys.executable, str(BUILD_DIST), "--root", str(root)],
                          capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stderr
    assert old.read_text() == "old release"
    assert "remove it by hand" in proc.stdout


def test_build_check_is_clear_without_a_committed_dist(tmp_path: Path):
    root = make_good_tree(tmp_path / "kit")
    proc = subprocess.run([sys.executable, str(BUILD_DIST), "--root", str(root), "--check"],
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout
    assert proc.stdout.startswith("CLEAR   ai-native-sdlc-3.0.0.zip builds the same twice")
    assert not (root / "dist").exists()  # --check builds in temp dirs only


def test_build_check_breaches_on_a_nondeterministic_build(tmp_path: Path, monkeypatch):
    root = make_good_tree(tmp_path / "kit")
    real, calls = build_dist.build, []

    def clock_build(r, out):  # a build that stamps entries with the time it ran
        calls.append(out)
        monkeypatch.setattr(build_dist, "FIXED_TIME", (2026, 12, 10, 0, 0, 2 * len(calls)))
        return real(r, out)

    monkeypatch.setattr(build_dist, "build", clock_build)
    state, lines = build_dist.check(root)
    assert state == "breach" and len(calls) == 2
    assert any("not deterministic" in ln for ln in lines)


def _rewrite(zpath: Path, sums: Path, edit) -> None:
    """Rewrite a built zip through edit(entries) and refresh SHA256SUMS to match it."""
    with zipfile.ZipFile(zpath) as zf:
        entries = [(i, zf.read(i)) for i in zf.infolist()]
    entries = edit(entries)
    with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_STORED) as zf:
        for info, data in entries:
            zf.writestr(info, data)
    sums.write_text(f"{hashlib.sha256(zpath.read_bytes()).hexdigest()}  {zpath.name}\n")


PREFIX = "ai-native-sdlc-3.0.0/"
BAD_BUILDS = {
    "LICENSE is shipped but missing from the zip":
        lambda es: [(i, d) for i, d in es if i.filename != PREFIX + "LICENSE"],
    "README.md in the zip differs from the tree":
        lambda es: [(i, d + b"x" if i.filename == PREFIX + "README.md" else d) for i, d in es],
    "ai-native-sdlc-3.0.0/notes.md is in the zip but is not a shipped file":
        lambda es: es + [(zipfile.ZipInfo(PREFIX + "notes.md", date_time=(2026, 12, 10, 0, 0, 0)), b"x")],
}


@pytest.mark.parametrize("needle", sorted(BAD_BUILDS))
def test_build_check_breaches_when_the_zip_does_not_hold_the_shipped_files(tmp_path: Path, monkeypatch,
                                                                           needle: str):
    root = make_good_tree(tmp_path / "kit")
    real = build_dist.build

    def bad_build(r, out):  # deterministic, so only the content check can catch it
        zpath, sums, files = real(r, out)
        _rewrite(zpath, sums, BAD_BUILDS[needle])
        return zpath, sums, files

    monkeypatch.setattr(build_dist, "build", bad_build)
    state, lines = build_dist.check(root)
    assert state == "breach"
    assert lines == [needle]


def test_build_check_breaches_when_sha256sums_does_not_match(tmp_path: Path, monkeypatch):
    root = make_good_tree(tmp_path / "kit")
    real = build_dist.build

    def bad_sums(r, out):
        zpath, sums, files = real(r, out)
        sums.write_text("0" * 64 + f"  {zpath.name}\n")
        return zpath, sums, files

    monkeypatch.setattr(build_dist, "build", bad_sums)
    state, lines = build_dist.check(root)
    assert state == "breach"
    assert lines == ["SHA256SUMS does not name ai-native-sdlc-3.0.0.zip with its digest"]


def test_build_check_breaches_when_a_tracked_file_is_gone(tmp_path: Path):
    root = make_good_tree(tmp_path / "kit")
    (root / "docs" / "getting-started.md").unlink()
    proc = subprocess.run([sys.executable, str(BUILD_DIST), "--root", str(root), "--check"],
                          capture_output=True, text=True)
    assert proc.returncode == 1
    assert "BREACH  build_dist: tracked but missing from the work tree: docs/getting-started.md" in proc.stdout


def test_build_refuses_without_version(tmp_path: Path):
    root = make_good_tree(tmp_path / "kit")
    (root / "VERSION").unlink()
    with pytest.raises(SystemExit):
        build_dist.build(root, tmp_path / "out")


def test_build_refuses_outside_a_git_work_tree(tmp_path: Path):
    root = make_good_tree(tmp_path / "kit")
    shutil.rmtree(root / ".git")
    with pytest.raises(SystemExit, match="not a git work tree"):
        build_dist.build(root, tmp_path / "out")


@pytest.mark.parametrize("part, needle", [("tests", "tests/"), ("LICENSE", "LICENSE")])
def test_build_refuses_when_a_required_part_is_not_tracked(tmp_path: Path, part: str, needle: str):
    root = make_good_tree(tmp_path / "kit")
    subprocess.run(["git", "-C", str(root), "rm", "-q", "--cached", "-r", part], check=True, env=GIT_ENV)
    with pytest.raises(SystemExit, match=needle):
        build_dist.build(root, tmp_path / "out")


def test_real_gitattributes_keeps_lf_and_binaries():
    text = (REPO / ".gitattributes").read_text()
    assert "* text eol=lf" in text and "*.zip binary" in text


# ------------------------------------------------------------- round 2: links, layers, consistency, statements

def test_zero_links_checked_is_cannot_measure(tmp_path: Path):
    write(tmp_path, "README.md", "# Kit\n\nNo links at all.\n")
    assert result(tmp_path, "links").status == "CANNOT-MEASURE"


def test_broken_backticked_path_in_docs_breaches(good: Path):
    p = good / "docs" / "getting-started.md"
    p.write_text(p.read_text() + "\nRead `docs/ai-native-sdlc/no-such-guide.md` next.\n")
    r = result(good, "links")
    assert r.status == "BREACH"
    assert any("no-such-guide.md" in d and "backticked" in d for d in r.details)


def test_installed_docs_paths_resolve_against_the_kit_docs(good: Path):
    r = result(good, "links")
    assert r.status == "CLEAR"
    (good / "docs" / "first-memory-surface.md").unlink()
    r = result(good, "links")
    assert r.status == "BREACH"
    assert any(d.startswith("templates/AGENTS.md") and "first-memory-surface.md" in d for d in r.details)


def test_placeholder_example_rows_are_not_paths(good: Path):
    p = good / "docs" / "getting-started.md"
    p.write_text(p.read_text() + "| `" + ph("DEFAULT_BRANCH") + "` | e.g. `docs/your-own-notes.md` |\n")
    assert result(good, "links").status == "CLEAR"


def test_subsection_without_layer_breaches(good: Path):
    p = good / "templates" / "AGENTS.md"
    p.write_text(p.read_text().replace("### Append, never rewrite\n\n**Layer:** invariant\n",
                                       "### Append, never rewrite\n"))
    r = result(good, "layers")
    assert r.status == "BREACH"
    assert any("### Append, never rewrite" in d for d in r.details)


def test_consistency_layer_mismatch_breaches(good: Path):
    p = good / "sdlc" / "rules" / "upstream.yaml"
    p.write_text(p.read_text().replace("    section: Push on green\n    layer: contract",
                                       "    section: Push on green\n    layer: binding"))
    r = result(good, "consistency")
    assert r.status == "BREACH"
    assert any("'push'" in d and "binding" in d and "contract" in d for d in r.details)


def test_consistency_missing_heading_breaches_naming_both(good: Path):
    p = good / "templates" / "AGENTS.md"
    p.write_text(p.read_text().replace("### Append, never rewrite", "### Append only"))
    r = result(good, "consistency")
    assert r.status == "BREACH"
    assert any("'append'" in d and "Append, never rewrite" in d for d in r.details)


def test_consistency_rule_without_section_breaches(good: Path):
    p = good / "sdlc" / "rules" / "upstream.yaml"
    p.write_text(p.read_text().replace("    section: Push on green\n", ""))
    r = result(good, "consistency")
    assert r.status == "BREACH" and any("'push' names no section" in d for d in r.details)


@pytest.mark.parametrize("remove", ["sdlc/rules/upstream.yaml", "templates/AGENTS.md"])
def test_consistency_missing_input_is_cannot_measure(good: Path, remove: str):
    (good / remove).unlink()
    assert result(good, "consistency").status == "CANNOT-MEASURE"


def test_consistency_with_no_rules_is_cannot_measure(good: Path):
    write(good, "sdlc/rules/upstream.yaml", "version: 1\nrules: []\n")
    assert result(good, "consistency").status == "CANNOT-MEASURE"


AF = Path("templates/modules/attention-factory/brief.md")


def test_statements_out_of_order_breaches(good: Path):
    p = good / AF
    p.write_text(p.read_text().replace("CONSTRUCTOR, HYPERGRAPH", "HYPERGRAPH, CONSTRUCTOR"))
    r = result(good, "statements")
    assert r.status == "BREACH" and any("order differs" in d for d in r.details)


def test_statements_missing_or_invented_breaches(good: Path):
    p = good / AF
    text = p.read_text()
    p.write_text(text.replace("REPLAY, ", ""))
    r = result(good, "statements")
    assert r.status == "BREACH" and any("missing: REPLAY" in d for d in r.details)
    p.write_text(text.replace("REPLAY, ", "REPLAY, FORESIGHT, "))
    r = result(good, "statements")
    assert r.status == "BREACH" and any("not a statement: FORESIGHT" in d for d in r.details)


def test_statements_named_elsewhere_but_not_listed_breaches(good: Path):
    write(good, str(AF), module_brief("attention-factory", "## Name What You Build (optional)\n\n"
                                                           "**Layer:** binding\n\nName one.\n"))
    write(good, "docs/layers.md", "# Layers\n\nThis build serves WATCH.\n")
    r = result(good, "statements")
    assert r.status == "BREACH" and "lists none" in r.reason


def test_statements_named_nowhere_is_skipped_not_clear(good: Path):
    write(good, str(AF), module_brief("attention-factory", "## Name What You Build (optional)\n\n"
                                                           "**Layer:** binding\n\nName one.\n"))
    r = result(good, "statements")
    assert r.status == "SKIPPED" and r.reason
    assert run_cli(good, "--only", "statements").returncode == 0


def test_statements_without_the_brief_is_cannot_measure(good: Path):
    (good / "templates" / "AGENTS.md").unlink()
    assert result(good, "statements").status == "CANNOT-MEASURE"


# ------------------------------------------------------------- version outside a clone

def test_unpacked_release_reads_clear(good: Path):
    shutil.rmtree(good / ".git")  # what an unzipped release looks like
    r = result(good, "version")
    assert r.status == "CLEAR"


# ------------------------------------------------------------- round 3: core and modules

def test_layers_read_every_module_brief(good: Path):
    r = result(good, "layers")
    assert r.status == "CLEAR" and "4 module brief(s)" in r.reason
    p = good / "templates/modules/quality/brief.md"
    p.write_text(p.read_text().replace("### Preflight\n\n**Layer:** binding\n", "### Preflight\n"))
    r = result(good, "layers")
    assert r.status == "BREACH"
    assert any(d.startswith("templates/modules/quality/brief.md:") and "### Preflight" in d for d in r.details)


def test_module_brief_without_its_opening_lines_breaches(good: Path):
    p = good / "templates/modules/done/brief.md"
    p.write_text(p.read_text().replace("# Module: done", "# Done").replace("**You need it when:**", "When:"))
    r = result(good, "layers")
    assert r.status == "BREACH"
    assert any("'# Module: done'" in d for d in r.details)
    assert any("You need it when" in d and "done/brief.md" in d for d in r.details)


def test_module_folder_without_a_brief_breaches(good: Path):
    write(good, "templates/modules/stray/commands/x.md", "# x\n")
    r = result(good, "layers")
    assert r.status == "BREACH" and any("templates/modules/stray/ has no brief.md" in d for d in r.details)


def test_modules_folder_with_no_brief_is_cannot_measure(good: Path):
    shutil.rmtree(good / "templates/modules")
    (good / "templates/modules").mkdir()
    for check in ("layers", "consistency"):
        assert result(good, check).status == "CANNOT-MEASURE", check


def test_placeholder_named_in_prose_but_not_in_the_table_breaches(good: Path):
    p = good / "docs/getting-started.md"
    write(good, "templates/modules/done/commands/morning.md", "# morning\n\nRun " + ph("DONE_TRACKER_CMD") + ".\n")
    p.write_text(p.read_text() + "\nSet " + ph("DONE_TRACKER_CMD") + " in your overlay.\n")
    r = result(good, "placeholders")
    assert r.status == "BREACH"
    assert any("DONE_TRACKER_CMD" in d and "templates/modules/done/commands/morning.md" in d for d in r.details)
    p.write_text(p.read_text().replace("| days to hold | done |\n",
                                       "| days to hold | done |\n| `" + ph("DONE_TRACKER_CMD") + "` | a command | done |\n"))
    assert result(good, "placeholders").status == "CLEAR"


def test_guide_without_a_placeholder_table_breaches(good: Path):
    write(good, "docs/getting-started.md", "# Getting started\n\nFill " + ph("DEFAULT_BRANCH") + " and "
          + ph("DONE_FLOOR") + ".\n\nThe kit has seven routines.\n")
    r = result(good, "placeholders")
    assert r.status == "BREACH" and any("no placeholder table" in d for d in r.details)


def test_module_routine_in_the_core_folder_breaches(good: Path):
    src = good / "templates/modules/done/commands/morning.md"
    write(good, "templates/.claude/commands/morning.md", src.read_text())
    src.unlink()
    r = result(good, "routines")
    assert r.status == "BREACH"
    assert any("morning.md is not one of the 3 core routines" in d and "modules/done/commands" in d
               for d in r.details)
    assert any("templates/modules/done/commands/morning.md is missing" in d for d in r.details)


def test_unknown_module_routine_breaches(good: Path):
    write(good, "templates/modules/quality/commands/extra.md", "# extra\n")
    r = result(good, "routines")
    assert r.status == "BREACH" and any("quality/commands/extra.md" in d for d in r.details)


def test_wrong_core_or_module_count_breaches(good: Path):
    p = good / "docs/getting-started.md"
    p.write_text(p.read_text().replace("three core routines", "four core routines"))
    r = result(good, "routines")
    assert r.status == "BREACH" and any("names 4 core routines; the kit has 3" in d for d in r.details)


def test_doc_without_the_total_breaches(good: Path):
    p = good / "docs/getting-started.md"
    p.write_text(p.read_text().replace("The kit has seven routines: three", "The kit has three"))
    r = result(good, "routines")
    assert r.status == "BREACH" and any("does not state the total, 7" in d for d in r.details)


def test_core_size_reports_bytes_and_placeholders(good: Path):
    r = result(good, "core-size")
    assert r.status == "CLEAR" and "bytes (max 10240)" in r.reason and "placeholders (max 6)" in r.reason


def test_core_size_breaches_past_10_kb_however_it_is_wrapped(good: Path):
    p = good / "templates/AGENTS.md"
    p.write_text(p.read_text() + ("word " * 15 + "\n") * 140)  # about 10.5 KB in short lines
    r = result(good, "core-size")
    assert r.status == "BREACH" and any("at most 10240" in d for d in r.details)


def test_core_size_breaches_past_6_placeholders(good: Path):
    p = good / "templates/AGENTS.md"
    extra = " ".join(ph(f"SLOT_{c}") for c in "ABCDEF")  # 6 more than DEFAULT_BRANCH: 7 distinct
    p.write_text(p.read_text() + "\n" + extra + "\n")
    r = result(good, "core-size")
    assert r.status == "BREACH" and any("7 distinct placeholders" in d for d in r.details)


def test_consistency_finds_a_section_in_a_module_and_says_where(good: Path):
    r = result(good, "consistency")
    assert r.status == "CLEAR" and "1 in modules" in r.reason
    assert any(d.startswith("gates: templates/modules/quality/brief.md:") for d in r.details)


def test_consistency_breaches_when_a_module_section_is_gone_or_doubled(good: Path):
    p = good / "templates/modules/quality/brief.md"
    text = p.read_text()
    p.write_text(text.replace("## Bring Your Own Gates", "## Gates"))
    r = result(good, "consistency")
    assert r.status == "BREACH" and any("'gates'" in d and "any templates/modules" in d for d in r.details)
    p.write_text(text)
    q = good / "templates/modules/done/brief.md"
    q.write_text(q.read_text() + "\n## Bring Your Own Gates\n\n**Layer:** contract\n\nAgain.\n")
    r = result(good, "consistency")
    assert r.status == "BREACH" and any("heading in 2 briefs" in d for d in r.details)


def test_installed_module_paths_resolve_to_the_module_brief(good: Path):
    assert result(good, "links").status == "CLEAR"
    shutil.rmtree(good / "templates/modules/done")
    r = result(good, "links")
    assert r.status == "BREACH" and any("modules/done.md" in d for d in r.details)


def test_build_refuses_when_modules_are_not_tracked(tmp_path: Path):
    root = make_good_tree(tmp_path / "kit")
    subprocess.run(["git", "-C", str(root), "rm", "-q", "--cached", "-r", "templates/modules"], check=True,
                   env=GIT_ENV)
    with pytest.raises(SystemExit, match="templates/modules/"):
        build_dist.build(root, tmp_path / "out")


def test_wrap_breaches_on_a_long_prose_line_only(good: Path):
    assert result(good, "wrap").status == "CLEAR"
    long = "x" * 81
    write(good, "templates/modules/done/commands/morning.md",
          "# morning\n\n```\n" + long + "\n```\n\n| " + long + " |\n\n" + "y" * 80 + "\n")
    assert result(good, "wrap").status == "CLEAR"  # fences, table rows and exactly 80 are fine
    write(good, "templates/AGENTS.md", (good / "templates/AGENTS.md").read_text() + "\n" + long + "\n")
    r = result(good, "wrap")
    assert r.status == "BREACH"
    assert any(d.startswith("templates/AGENTS.md:") and "81 characters" in d for d in r.details)


def test_wrap_with_no_templates_markdown_is_cannot_measure(tmp_path: Path):
    write(tmp_path, "templates/notes.txt", "not markdown\n")
    assert result(tmp_path, "wrap").status == "CANNOT-MEASURE"


def test_wrap_breaches_when_a_blockquote_line_loses_its_marker(good: Path):
    write(good, "templates/quote.md", "# Q\n\n> a quoted line that was rewrapped\n  and lost its marker\n")
    r = result(good, "wrap")
    assert r.status == "BREACH"
    assert any("blockquote" in d for d in r.details)


def test_routines_breaches_when_front_matter_is_folded_into_prose(good: Path):
    write(good, "templates/.claude/commands/lane.md",
          "--- description: the lane routine, rewrapped into\nprose. ---\n\n# lane\n")
    r = result(good, "routines")
    assert r.status == "BREACH"
    assert any("front matter" in d for d in r.details)
