# SPDX-License-Identifier: MIT
"""Three-state push gate.

Every reading is one of four words, kept distinct:

    clear           the check ran and found nothing it gates on
    breach          the check ran and found what it gates on
    cannot-measure  the check could not run; ``reason`` names the pass that failed
    skipped         the check does not apply here (a value it needs is unset),
                    and ``reason`` says which value and why

The gate blocks on breach AND on cannot-measure: "could not look" is never
read as "nothing there". Skipped never blocks, because a step that does not
apply is not a failure.

Exit codes: 0 pass, 1 breach, 2 cannot-measure (both non-zero codes block).

Usage:  python3 -m sdlc.gate <target>
"""
from __future__ import annotations

import sys
from dataclasses import asdict, dataclass, field

CLEAR = "clear"
BREACH = "breach"
CANNOT = "cannot-measure"
SKIPPED = "skipped"
STATES = (CLEAR, BREACH, CANNOT, SKIPPED)

EXIT_PASS, EXIT_BREACH, EXIT_CANNOT = 0, 1, 2


@dataclass
class Reading:
    check: str
    state: str
    reason: str = ""
    next_action: str = ""
    detail: dict = field(default_factory=dict)
    gates: bool = True  # False: reported, never counted by the gate

    def __post_init__(self) -> None:
        if self.state not in STATES:
            raise ValueError(f"unknown state {self.state!r} for {self.check}")
        if self.state in (CANNOT, SKIPPED) and not self.reason:
            raise ValueError(f"{self.check}: {self.state} must say why")

    def as_dict(self) -> dict:
        return asdict(self)


def verdict(readings: list[Reading]) -> tuple[str, int, list[Reading]]:
    """Fold readings into one gate verdict. Breach outranks cannot-measure."""
    counted = [r for r in readings if r.gates]
    breaches = [r for r in counted if r.state == BREACH]
    blind = [r for r in counted if r.state == CANNOT]
    if breaches:
        return BREACH, EXIT_BREACH, breaches + blind
    if blind:
        return CANNOT, EXIT_CANNOT, blind
    return CLEAR, EXIT_PASS, []


def main(argv: list[str] | None = None) -> int:
    from . import doctor  # local import: doctor imports this module

    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    target = argv[0] if argv else "."
    readings = doctor.run(target)
    state, code, blocking = verdict(readings)
    print(doctor.format_screen(readings))
    if code == EXIT_PASS:
        print("gate: clear, push may proceed")
    else:
        names = ", ".join(f"{r.check} ({r.state})" for r in blocking)
        print(f"gate: {state}, push blocked by {names}")
    return code


if __name__ == "__main__":
    sys.exit(main())
