# SPDX-License-Identifier: MIT
"""Ratchet engine: shrink is free, growth is red.

A baseline file (``.sdlc/ratchet.json``) records, per class, the lowest count
ever observed and the version token of the detector that took it.

    current <= baseline, same detector   clear (update() tightens on shrink)
    current >  baseline, same detector   breach (update() never raises it)
    detector token differs               cannot-measure: a floor is only a floor
                                         if the same instrument took it.
                                         update() re-seeds the class and says so.
    detector could not read              cannot-measure, naming the pass
    count 0 with nothing scanned         cannot-measure (zero with no evidence)
    class not in the baseline            cannot-measure until update() seeds it
    baseline unreadable or wrong schema  cannot-measure; --update refuses and
                                         never re-seeds over a file it cannot read

Growth is allowed only by ``acknowledge()``, which raises the floor and keeps
the reason beside it, so every raise is visible in the file.

Usage:  python3 -m sdlc.ratchet <target> [--update]
        python3 -m sdlc.ratchet <target> --ack <class> --reason "<why>"
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

from .gate import BREACH, CANNOT, CLEAR, Reading

SCHEMA = "sdlc.ratchet.v1"
BASELINE_REL = ".sdlc/ratchet.json"


@dataclass
class Count:
    """One detector's reading of one class."""

    value: int | None
    detector: str
    population: int | None = None  # how many things were scanned
    reason: str = ""  # required when value is None


def empty_baseline() -> dict:
    return {"schema": SCHEMA, "classes": {}}


def load(path: Path) -> tuple[dict | None, str]:
    """Return (baseline, problem). problem is '' when the file read cleanly."""
    if not path.exists():
        return None, f"no baseline at {path.name}; run the ratchet with --update to seed it"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return None, f"baseline unreadable: {exc}"
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        return None, f"baseline schema is not {SCHEMA}"
    data.setdefault("classes", {})
    return data, ""


def dumps(baseline: dict) -> str:
    return json.dumps(baseline, indent=2, sort_keys=True) + "\n"


def evaluate(baseline: dict, counts: dict[str, Count]) -> list[Reading]:
    out: list[Reading] = []
    classes = baseline.get("classes", {})
    for name in sorted(set(classes) | set(counts)):
        check = f"ratchet:{name}"
        base = classes.get(name)
        cur = counts.get(name)
        if cur is None:
            out.append(Reading(check, CANNOT, f"no detector registered for class {name!r}",
                               "register a detector or remove the class from the baseline"))
            continue
        if cur.value is None:
            out.append(Reading(check, CANNOT, f"detector {cur.detector} could not read: {cur.reason}"))
            continue
        if cur.value == 0 and cur.population == 0:
            out.append(Reading(check, CANNOT, "count is 0 but nothing was scanned (zero with no evidence)"))
            continue
        if base is None:
            out.append(Reading(check, CANNOT, f"class {name!r} has no baseline yet",
                               "run the ratchet with --update to seed it"))
            continue
        if base.get("detector") != cur.detector:
            out.append(Reading(
                check, CANNOT,
                f"baseline taken by detector {base.get('detector')}, current is {cur.detector}",
                "run with --update to re-seed this class (a re-zero, not a regression)"))
            continue
        floor = int(base["count"])
        detail = {"baseline": floor, "current": cur.value}
        if cur.value > floor:
            out.append(Reading(check, BREACH, f"grew from {floor} to {cur.value}",
                               "shrink it back, or acknowledge the growth with --ack and a reason",
                               detail))
        else:
            out.append(Reading(check, CLEAR, f"{cur.value} against a floor of {floor}", "", detail))
    return out


def update(baseline: dict | None, counts: dict[str, Count]) -> tuple[dict, list[str]]:
    """Seed new classes, tighten on shrink, re-seed on a detector change.

    Never raises a floor on growth. Returns (new_baseline, notes).
    """
    new = json.loads(json.dumps(baseline)) if baseline else empty_baseline()
    classes = new.setdefault("classes", {})
    notes: list[str] = []
    for name, cur in sorted(counts.items()):
        if cur.value is None or (cur.value == 0 and cur.population == 0):
            notes.append(f"{name}: not seeded (cannot measure)")
            continue
        base = classes.get(name)
        if base is None:
            classes[name] = {"count": cur.value, "detector": cur.detector}
            notes.append(f"{name}: seeded at {cur.value}")
        elif base.get("detector") != cur.detector:
            notes.append(f"{name}: re-zeroed {base.get('count')} -> {cur.value} "
                         f"(detector {base.get('detector')} -> {cur.detector}), not a regression")
            classes[name] = {"count": cur.value, "detector": cur.detector}
        elif cur.value < int(base["count"]):
            notes.append(f"{name}: tightened {base['count']} -> {cur.value}")
            base["count"] = cur.value
        elif cur.value > int(base["count"]):
            notes.append(f"{name}: grew {base['count']} -> {cur.value}; floor NOT raised")
    return new, notes


def acknowledge(baseline: dict, name: str, value: int, detector: str, reason: str) -> dict:
    """Raise one floor on purpose. The reason is kept in the file."""
    if not reason.strip():
        raise ValueError("an acknowledgement needs a reason")
    new = json.loads(json.dumps(baseline))
    cls = new.setdefault("classes", {}).setdefault(name, {"count": value, "detector": detector})
    acks = cls.setdefault("acknowledgements", [])
    acks.append({"from": cls.get("count"), "to": value, "reason": reason.strip()})
    cls["count"] = value
    cls["detector"] = detector
    return new


def main(argv: list[str] | None = None) -> int:
    import argparse

    from . import doctor
    from .gate import verdict

    p = argparse.ArgumentParser(prog="sdlc.ratchet", description="Shrink is free, growth is red.")
    p.add_argument("target", nargs="?", default=".")
    p.add_argument("--update", action="store_true", help="seed new classes and tighten on shrink")
    p.add_argument("--ack", metavar="CLASS", help="raise one floor on purpose (needs --reason)")
    p.add_argument("--reason", default="", help="why the growth is accepted; kept in the file")
    a = p.parse_args(argv)
    root = Path(a.target)
    path = root / BASELINE_REL
    counts = doctor.ratchet_counts(root)
    baseline, problem = load(path)
    if a.ack:
        if baseline is None or a.ack not in counts or counts[a.ack].value is None:
            print(f"cannot-measure: cannot acknowledge {a.ack}: {problem or 'no reading'}")
            return 2
        if not a.reason.strip():
            print("refused: an acknowledgement needs --reason")
            return 1
        c = counts[a.ack]
        path.write_text(dumps(acknowledge(baseline, a.ack, c.value, c.detector, a.reason)), encoding="utf-8")
        print(f"acknowledged {a.ack} at {c.value}")
        return 0
    if a.update:
        if baseline is None and path.exists():
            print(f"cannot-measure: {problem}. --update refuses to re-seed over a file it cannot read; "
                  f"fix or move {BASELINE_REL} by hand, then run --update again.")
            return 2
        new, notes = update(baseline, counts)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(dumps(new), encoding="utf-8")
        print("\n".join(notes) or "no change")
        return 0
    if baseline is None:
        print(f"cannot-measure: {problem}")
        return 2
    readings = evaluate(baseline, counts)
    for r in readings:
        print(f"{r.state:15} {r.check}  {r.reason}")
    return verdict(readings)[1]


if __name__ == "__main__":
    sys.exit(main())
