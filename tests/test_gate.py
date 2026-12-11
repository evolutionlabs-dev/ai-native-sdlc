# SPDX-License-Identifier: MIT
import pytest

from sdlc.gate import (BREACH, CANNOT, CLEAR, EXIT_BREACH, EXIT_CANNOT, EXIT_PASS, SKIPPED, STATES, Reading,
                       run_tests, verdict, verdict_line)


def test_cannot_measure_blocks_like_breach():
    assert verdict([Reading("a", CLEAR), Reading("b", CANNOT, "pass x failed")])[1] == EXIT_CANNOT
    assert verdict([Reading("a", BREACH)])[1] == EXIT_BREACH
    assert verdict([Reading("a", BREACH), Reading("b", CANNOT, "x")])[0] == BREACH


def test_skipped_is_not_counted_and_never_stands_in_for_clear():
    assert verdict([Reading("a", CLEAR), Reading("b", SKIPPED, "no CI")])[1] == EXIT_PASS
    # nothing counted: the gate looked at nothing, so it cannot say clear
    assert verdict([Reading("b", SKIPPED, "no CI")])[:2] == (CANNOT, EXIT_CANNOT)
    assert verdict([])[:2] == (CANNOT, EXIT_CANNOT)
    assert SKIPPED not in STATES and STATES == (CLEAR, BREACH, CANNOT)


def test_ungated_readings_are_reported_not_counted():
    assert verdict([Reading("t", CLEAR), Reading("w", BREACH, gates=False)])[1] == EXIT_PASS


def test_a_clear_nothing_enforces_says_so():
    hooked = [Reading("t", CLEAR), Reading("push_gate", CLEAR, gates=False)]
    assert verdict_line(hooked) == "clear"
    for state, why in ((SKIPPED, "no CI and no hook"), (BREACH, "CI never calls it")):
        loose = [Reading("t", CLEAR), Reading("push_gate", state, why, gates=False)]
        assert verdict_line(loose) == "clear (not enforced: no hook or CI calls this gate)"
    blocked = [Reading("t", BREACH), Reading("push_gate", SKIPPED, "x", gates=False)]
    assert verdict_line(blocked) == "breach, blocked by t (breach)"


def test_no_test_command_is_cannot_measure(tmp_path):
    assert run_tests(tmp_path, None, "no runner found").state == CANNOT
    assert run_tests(tmp_path, "python -c pass").state == CLEAR
    assert run_tests(tmp_path, "python -c 'raise SystemExit(4)'").state == BREACH


def test_states_must_explain_themselves():
    with pytest.raises(ValueError):
        Reading("a", CANNOT)
    with pytest.raises(ValueError):
        Reading("a", SKIPPED)
    with pytest.raises(ValueError):
        Reading("a", "ok")
