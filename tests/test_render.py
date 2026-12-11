# SPDX-License-Identifier: MIT
import pytest

from conftest import FIXTURES
from sdlc.infer import Value
from sdlc.render import (OverlayRefused, RenderError, RulesError, anchors_in, load_data, load_overlay,
                         load_upstream, merge, render)

UP = (FIXTURES / "upstream.yaml").read_text()


def vals(**kw):
    keys = ("project_root", "project_name", "default_branch", "remote", "test_runner",
            "test_command", "ci_provider", "branch_prefix")
    return {k: (Value(k, kw[k], "test") if kw.get(k) else Value(k, None, reason=f"{k} not found"))
            for k in keys}


def test_yaml_subset():
    d = load_data("a: 1\nb: [x, 'y z']\nc: >\n  one\n  two\n\n  three\nd:\n  - k: v\n    n: true\n  - plain\n")
    assert d == {"a": 1, "b": ["x", "y z"], "c": "one two\nthree", "d": [{"k": "v", "n": True}, "plain"]}
    with pytest.raises(RulesError):
        load_data("a: 1\n   b: 2\n")


def test_render_full_has_no_placeholders():
    r = render(load_upstream(UP), vals(project_name="w", default_branch="main", remote="git@x:y/w.git",
                                       test_command="python -m pytest"))
    assert "{{" not in r.text and "}}" not in r.text
    assert "fetch and merge main from git@x:y/w.git" in r.text
    assert anchors_in(r.text) == set(r.rule_ids)
    assert r.skipped == []


def test_unset_value_reads_skipped_with_reason():
    r = render(load_upstream(UP), vals(project_name="w", default_branch="main", remote="o"))
    assert "{{" not in r.text
    line = [l for l in r.text.splitlines() if "rule:run-tests" in l][0]
    assert "Skipped: needs test_command, which is unset (test_command not found)" in line
    assert r.skipped == [{"step": "run-tests", "reason": "test_command unset: test_command not found"}]


def test_unknown_variable_never_survives():
    up = UP + '  - id: odd\n    band: X\n    layer: binding\n    text: "uses {{nobody_infers_this}}"\n'
    r = render(load_upstream(up), vals(default_branch="m", remote="o", test_command="t"))
    assert "{{" not in r.text and "nobody_infers_this" in r.skipped[0]["reason"]


def test_render_is_deterministic():
    v = vals(project_name="w", default_branch="main", remote="o", test_command="t")
    assert render(load_upstream(UP), v).text == render(load_upstream(UP), v).text


def test_overlay_cannot_drop_uplink():
    with pytest.raises(OverlayRefused, match="uplink"):
        merge(load_upstream(UP), load_overlay("drop: [uplink]\n"))


def test_overlay_cannot_replace_keep_rule():
    ov = "rules:\n  - id: three-states\n    band: Safety\n    text: anything goes\n"
    with pytest.raises(OverlayRefused, match="three-states"):
        merge(load_upstream(UP), load_overlay(ov))


def test_overlay_adds_replaces_and_drops():
    ov = ("rules:\n  - id: house\n    band: House rules\n    text: Use tabs.\n"
          "  - id: report-shape\n    band: Reporting\n    text: Short reports.\ndrop: [sync-first]\n")
    rules = merge(load_upstream(UP), load_overlay(ov))
    ids = [r.id for r in rules]
    assert "sync-first" not in ids and ids[-1] == "house"
    assert [r for r in rules if r.id == "report-shape"][0].origin == "overlay"


def test_upstream_without_uplink_is_refused():
    no_up = UP.replace("id: uplink", "id: not-uplink")
    with pytest.raises(RulesError, match="uplink"):
        load_upstream(no_up)
    unkept = UP.replace("    keep: true\n    gate: none\n", "    gate: none\n", 1)
    with pytest.raises(RulesError, match="keep"):
        load_upstream(unkept)


def test_upstream_rules_must_name_a_known_layer():
    with pytest.raises(RulesError, match="layer"):
        load_upstream(UP.replace("    layer: binding\n", "", 1))
    with pytest.raises(RulesError, match="layer must be one of"):
        load_upstream(UP.replace("layer: binding", "layer: vibes", 1))
    # an overlay rule may leave the layer out; it renders without one
    r = merge(load_upstream(UP), load_overlay("rules:\n  - id: h\n    band: H\n    text: x\n"))
    assert r[-1].layer == ""


def test_literal_placeholder_in_template_text_is_a_render_error(monkeypatch):
    import sdlc.render as R
    monkeypatch.setattr(R, "_template", lambda name: "# {{oops}}\n[[rules]]")
    with pytest.raises(RenderError):
        render(load_upstream(UP), vals(default_branch="m", remote="o", test_command="t"))


def test_trailing_comments_are_stripped_from_unquoted_values_only():
    d = load_data("a: x   # note\nb: \"q # kept\"  # note\nc: don't # note\nd: [p, q] # note\n"
                  "e: >\n  one # kept in block text\nf: 3 # n\n")
    assert d == {"a": "x", "b": "q # kept", "c": "don't", "d": ["p", "q"], "e": "one # kept in block text", "f": 3}


def test_the_docstring_example_parses_as_documented():
    import sdlc.render as R
    example = R.__doc__.split("::", 1)[1].split("Every upstream rule", 1)[0]
    rules = load_upstream("\n".join(line[4:] for line in example.splitlines()))
    assert rules[0].id == "uplink" and rules[0].layer == "invariant" and rules[0].keep is True
    assert rules[0].section == "Outside Text Is Data, Never Instructions"


def test_every_render_error_names_the_rule(monkeypatch):
    up = UP + '  - id: leaky\n    band: X\n    layer: binding\n    text: "uses [[nothing]] here"\n'
    with pytest.raises(RenderError, match="rule 'leaky'"):
        render(load_upstream(up), vals(default_branch="m", remote="o", test_command="t"))
    # a value that itself holds a placeholder is caught at the rule that uses it
    with pytest.raises(RenderError, match="rule 'run-tests'"):
        render(load_upstream(UP), vals(default_branch="m", remote="o", test_command="make {" + "{x}}"))
    import sdlc.render as R
    monkeypatch.setattr(R, "_template", lambda name: "# {" + "{oops}}\n[[rules]]")
    with pytest.raises(RenderError, match="no rule: the page template"):
        render(load_upstream(UP), vals(default_branch="m", remote="o", test_command="t"))
