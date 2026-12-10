# SPDX-License-Identifier: MIT
from sdlc import boot_cost
from sdlc.gate import CANNOT
from sdlc.labels import LABELS, commands


def test_boot_cost_measures_bytes_and_labels_the_estimate(tmp_path):
    (tmp_path / "AGENTS.md").write_text("abcd" * 10)
    m = boot_cost.measure(tmp_path)
    assert m["bytes"] == 40 and m["est_tokens_chars_div_4"] == 10
    assert boot_cost.measure(tmp_path, {"AGENTS.md": None})["files"] == {}


def test_boot_cost_without_files_or_floor_is_cannot_measure(tmp_path):
    assert boot_cost.reading(tmp_path, None, "x").state == CANNOT
    (tmp_path / "AGENTS.md").write_text("x")
    r = boot_cost.reading(tmp_path, None, "no baseline")
    assert r.state == CANNOT and "no baseline" in r.reason


def test_labels_cover_the_memory_families_and_skip_without_github():
    fams = {n.split("/")[0] for n, _, _ in LABELS}
    assert {"state", "type", "priority"} <= fams
    assert commands(None)[1] and commands("https://gitlab.com/a/b.git")[1]
    cmds, why = commands("https://github.com/a/b.git")
    assert not why and len(cmds) == len(LABELS) and cmds[0].startswith("gh label create")
