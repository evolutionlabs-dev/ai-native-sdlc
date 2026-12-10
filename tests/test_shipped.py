# SPDX-License-Identifier: MIT
"""The kit's own rules and tools, as shipped."""
import re
import subprocess
import sys

from conftest import KIT, make_repo
from sdlc.infer import infer
from sdlc.render import LAYERS, RULES_DIR, load_upstream, merge, render

SHIPPED = (RULES_DIR / "upstream.yaml").read_text()
TOOL_FILES = [KIT / "adopt.py", *sorted((KIT / "sdlc").rglob("*.py")), *sorted((KIT / "sdlc").rglob("*.yaml")),
              *sorted((KIT / "sdlc/templates").glob("*"))]


def test_every_shipped_rule_has_a_layer_and_a_why():
    rules = load_upstream(SHIPPED)
    assert len(rules) >= 10
    for r in rules:
        assert r.layer in LAYERS, r.id
        assert r.why, r.id
    keep = {r.id for r in rules if r.keep}
    assert {"uplink", "three-states", "stop-classes", "report-shape"} <= keep


def test_shipped_rules_render_cleanly_on_a_fresh_repo(tmp_path):
    repo = make_repo(tmp_path / "fresh", {"README.md": "# x\n"}, remote=None)
    r = render(merge(load_upstream(SHIPPED), None), infer(repo))
    assert "{{" not in r.text and "[[" not in r.text
    assert len(r.text.encode()) < 8000  # one page: the boot file stays small


def test_no_em_dashes_and_no_retired_vocabulary():
    retired = re.compile("|".join(["quarter" + "back", "sub-" + "qb", chr(0x2014)]), re.I)
    for p in TOOL_FILES:
        hits = [n for n, line in enumerate(p.read_text().splitlines(), 1) if retired.search(line)]
        assert not hits, f"{p.relative_to(KIT)} lines {hits}"


def test_cli_help():
    for args in (["adopt.py", "--help"], ["-m", "sdlc", "--help"], ["-m", "sdlc.ratchet", "--help"]):
        cp = subprocess.run([sys.executable, *args], capture_output=True, text=True, cwd=KIT)
        assert cp.returncode == 0, (args, cp.stderr)
        assert cp.stdout.strip()


def test_a_vendored_kit_does_not_borrow_the_host_commit(tmp_path):
    import shutil

    from sdlc.edition import kit_identity
    host = make_repo(tmp_path / "host", {"README.md": "# host\n"}, remote=None)
    vendored = host / "tools" / "kit"
    shutil.copytree(KIT / "sdlc", vendored / "sdlc", ignore=shutil.ignore_patterns("__pycache__"))
    ident = kit_identity(vendored)
    assert ident["commit"] is None and "own git checkout" in ident["commit_reason"]
