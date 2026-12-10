# SPDX-License-Identifier: MIT
import pytest

from sdlc.gate import BREACH, CANNOT, CLEAR, EXIT_BREACH, EXIT_CANNOT, EXIT_PASS, SKIPPED, Reading, verdict


def test_cannot_measure_blocks_like_breach():
    assert verdict([Reading("a", CLEAR), Reading("b", CANNOT, "pass x failed")])[1] == EXIT_CANNOT
    assert verdict([Reading("a", BREACH)])[1] == EXIT_BREACH
    assert verdict([Reading("a", BREACH), Reading("b", CANNOT, "x")])[0] == BREACH


def test_skipped_and_clear_pass():
    assert verdict([Reading("a", CLEAR), Reading("b", SKIPPED, "no tests")])[1] == EXIT_PASS


def test_ungated_readings_are_reported_not_counted():
    assert verdict([Reading("w", BREACH, gates=False)])[1] == EXIT_PASS


def test_states_must_explain_themselves():
    with pytest.raises(ValueError):
        Reading("a", CANNOT)
    with pytest.raises(ValueError):
        Reading("a", SKIPPED)
    with pytest.raises(ValueError):
        Reading("a", "ok")
