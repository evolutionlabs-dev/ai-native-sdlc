# SPDX-License-Identifier: MIT
import pytest

from sdlc.gate import BREACH, CANNOT, CLEAR
from sdlc.ratchet import Count, acknowledge, evaluate, update


def states(base, counts):
    return {r.check.split(":", 1)[1]: r.state for r in evaluate(base, counts)}


def test_seed_then_shrink_is_free_and_growth_is_red():
    base, notes = update(None, {"a": Count(10, "a@1", 3)})
    assert base["classes"]["a"]["count"] == 10 and "seeded" in notes[0]
    assert states(base, {"a": Count(7, "a@1", 3)}) == {"a": CLEAR}
    base, notes = update(base, {"a": Count(7, "a@1", 3)})
    assert base["classes"]["a"]["count"] == 7 and "tightened" in notes[0]
    assert states(base, {"a": Count(8, "a@1", 3)}) == {"a": BREACH}
    base2, notes = update(base, {"a": Count(8, "a@1", 3)})
    assert base2["classes"]["a"]["count"] == 7 and "NOT raised" in notes[0]


def test_detector_token_change_reads_cannot_measure_then_reseeds():
    base, _ = update(None, {"a": Count(10, "a@1", 1)})
    r = evaluate(base, {"a": Count(50, "a@2", 1)})[0]
    assert r.state == CANNOT and "a@1" in r.reason and "a@2" in r.reason
    base, notes = update(base, {"a": Count(50, "a@2", 1)})
    assert "re-zeroed" in notes[0] and "not a regression" in notes[0]
    assert states(base, {"a": Count(50, "a@2", 1)}) == {"a": CLEAR}


def test_blind_readings_are_cannot_measure_never_zero():
    base, _ = update(None, {"a": Count(0, "a@1", 2)})
    got = {r.check: r for r in evaluate(base, {"a": Count(None, "a@1", reason="file unreadable"),
                                                "b": Count(0, "b@1", population=0),
                                                "c": Count(3, "c@1", 1)})}
    assert got["ratchet:a"].state == CANNOT and "file unreadable" in got["ratchet:a"].reason
    assert got["ratchet:b"].state == CANNOT and "zero with no evidence" in got["ratchet:b"].reason
    assert got["ratchet:c"].state == CANNOT and "no baseline" in got["ratchet:c"].reason
    orphan = evaluate({"classes": {"z": {"count": 1, "detector": "z@1"}}}, {})[0]
    assert orphan.state == CANNOT and "no detector" in orphan.reason


def test_acknowledge_raises_with_a_recorded_reason():
    base, _ = update(None, {"a": Count(5, "a@1", 1)})
    with pytest.raises(ValueError):
        acknowledge(base, "a", 9, "a@1", "  ")
    base = acknowledge(base, "a", 9, "a@1", "added the deploy rule")
    assert base["classes"]["a"]["count"] == 9
    assert base["classes"]["a"]["acknowledgements"] == [{"from": 5, "to": 9, "reason": "added the deploy rule"}]
