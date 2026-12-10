# SPDX-License-Identifier: MIT
"""Three-state push gate.

Every gauge reads one of three states:

    clear           the check ran and found nothing it gates on
    breach          the check ran and found what it gates on
    cannot-measure  the check could not run; ``reason`` names what failed

A check that does not apply here reads ``skipped``. Skipped is not a fourth
state: it is reported, with the value it needed and why that is unset, and
it is never counted, neither as clear nor as a block. A verdict with nothing
counted is cannot-measure, never clear.

The gate blocks on breach AND on cannot-measure: "could not look" is never
read as "nothing there".

``sdlc gate`` is a minimal version of the push gate the brief describes. It
runs the doctor, then runs the test command and reads its exit code. The
command is ``--test-command`` when given, otherwise the one inferred from the
repository. No test command means cannot-measure, never clear. On a prose
install (AGENTS.md, no .sdlc/edition.json) the doctor's adopt-path checks
read "skipped: prose install", so the verdict rests on the tests and the
other checks that apply. A command that
starts with ``python`` or ``python3`` runs on the interpreter running the gate.

Exit codes: 0 clear, 1 breach, 2 cannot-measure (both non-zero codes block).

Usage:  python3 -m sdlc.gate <target> [--test-command CMD] [--timeout SECONDS]
"""
from __future__ import annotations

import shlex
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

CLEAR = "clear"
BREACH = "breach"
CANNOT = "cannot-measure"
STATES = (CLEAR, BREACH, CANNOT)
SKIPPED = "skipped"  # not a state: the check does not apply here
MARKS = STATES + (SKIPPED,)
NOT_ENFORCED = "clear (not enforced: no hook or CI calls this gate)"

EXIT_PASS, EXIT_BREACH, EXIT_CANNOT = 0, 1, 2
PYTEST_NO_TESTS = 5
DEFAULT_TIMEOUT = 1800


@dataclass
class Reading:
    check: str
    state: str
    reason: str = ""
    next_action: str = ""
    detail: dict = field(default_factory=dict)
    gates: bool = True  # False: reported, never counted by the gate

    def __post_init__(self) -> None:
        if self.state not in MARKS:
            raise ValueError(f"unknown state {self.state!r} for {self.check}")
        if self.state in (CANNOT, SKIPPED) and not self.reason:
            raise ValueError(f"{self.check}: {self.state} must say why")

    def as_dict(self) -> dict:
        return asdict(self)


def verdict(readings: list[Reading]) -> tuple[str, int, list[Reading]]:
    """Fold readings into one gate verdict. Breach outranks cannot-measure.

    Skipped and ungated readings are not counted. Nothing counted is
    cannot-measure: an empty gate has looked at nothing.
    """
    counted = [r for r in readings if r.gates and r.state != SKIPPED]
    breaches = [r for r in counted if r.state == BREACH]
    blind = [r for r in counted if r.state == CANNOT]
    if breaches:
        return BREACH, EXIT_BREACH, breaches + blind
    if blind:
        return CANNOT, EXIT_CANNOT, blind
    if not counted:
        return CANNOT, EXIT_CANNOT, []
    return CLEAR, EXIT_PASS, []


def enforced(readings: list[Reading]) -> bool:
    """True only when a pre-push hook or CI step is known to run this gate."""
    return any(r.check == "push_gate" and r.state == CLEAR for r in readings)


def verdict_line(readings: list[Reading]) -> str:
    """The verdict as one phrase. A clear that nothing enforces says so."""
    state, _, blocking = verdict(readings)
    if state == CLEAR:
        return CLEAR if enforced(readings) else NOT_ENFORCED
    if not blocking:
        return f"{state}, nothing was measured"
    names = ", ".join(f"{r.check} ({r.state})" for r in blocking)
    return f"{state}, blocked by {names}"


def _argv(command: str) -> list[str]:
    argv = shlex.split(command)
    if argv and argv[0] in ("python", "python3"):
        argv[0] = sys.executable
    return argv


def run_tests(root: Path, command: str | None, source: str = "", timeout: int = DEFAULT_TIMEOUT) -> Reading:
    """Run the test command in root and read its exit code."""
    if not command:
        return Reading("tests", CANNOT, f"no test command, so the gate cannot measure the tests ({source})"
                       if source else "no test command, so the gate cannot measure the tests",
                       "add a test runner, or pass --test-command to the gate")
    try:
        argv = _argv(command)
    except ValueError as exc:
        return Reading("tests", CANNOT, f"`{command}` could not be parsed: {exc}")
    if not argv:
        return Reading("tests", CANNOT, "the test command is empty")
    try:
        cp = subprocess.run(argv, cwd=str(root), capture_output=True, text=True, timeout=timeout,
                            stdin=subprocess.DEVNULL, check=False)
    except FileNotFoundError:
        return Reading("tests", CANNOT, f"`{command}` could not start: {argv[0]} was not found",
                       "install the test runner where the gate runs")
    except subprocess.TimeoutExpired:
        return Reading("tests", CANNOT, f"`{command}` ran past {timeout} seconds and was stopped",
                       "raise --timeout, or make the suite faster")
    except OSError as exc:
        return Reading("tests", CANNOT, f"`{command}` could not start: {exc}")
    tail = (cp.stdout + cp.stderr).strip().splitlines()[-10:]
    detail = {"command": command, "exit": cp.returncode, "tail": tail}
    if cp.returncode == 0:
        return Reading("tests", CLEAR, f"`{command}` exited 0", "", detail)
    if cp.returncode == PYTEST_NO_TESTS and "pytest" in command:
        return Reading("tests", CANNOT, f"`{command}` collected no tests (exit 5); zero tests is not a pass",
                       "add tests, or point the gate at the right test path", detail)
    return Reading("tests", BREACH, f"`{command}` exited {cp.returncode}",
                   "read the test output; fix the failure before pushing", detail)


def main(argv: list[str] | None = None) -> int:
    import argparse

    from . import doctor  # local import: doctor imports this module
    from .infer import infer

    first, _, rest = __doc__.partition("\n")
    ap = argparse.ArgumentParser(prog="sdlc.gate", description=first, epilog=rest,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target", nargs="?", default=".")
    ap.add_argument("--test-command", help="the command whose exit code the gate reads (default: inferred)")
    ap.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT, help="seconds before the test run is stopped")
    a = ap.parse_args(sys.argv[1:] if argv is None else argv)
    root = Path(a.target).resolve()
    readings = doctor.run(root)
    if a.test_command:
        command, source = a.test_command, "from --test-command"
    else:
        v = infer(root)["test_command"]
        command, source = v.value, (v.source if v.is_set else v.reason)
    if root.is_dir():
        ran = run_tests(root, command, source, a.timeout)
    else:
        ran = Reading("tests", CANNOT, f"{root} is not a directory, so no test could run")
    readings = [ran if r.check == "tests" else r for r in readings]
    if not any(r.check == "tests" for r in readings):
        readings.append(ran)
    _, code, _ = verdict(readings)
    print(doctor.format_screen(readings))
    if ran.state == BREACH and ran.detail.get("tail"):
        print("\ntest output (last lines):")
        print("\n".join("  " + line for line in ran.detail["tail"]))
    line = verdict_line(readings)
    print(f"gate: {line}" + (", push may proceed" if code == EXIT_PASS else ""))
    return code


if __name__ == "__main__":
    sys.exit(main())
