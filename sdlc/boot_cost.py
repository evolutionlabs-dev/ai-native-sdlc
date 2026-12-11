# SPDX-License-Identifier: MIT
"""Boot cost: what an agent reads before it works, measured in bytes.

The boot files are AGENTS.md and CLAUDE.md at the repository root. Bytes are
exact. Tokens are reported only as an estimate under their own label
("chars/4"); no tokenizer is bundled, so no real token count is claimed.

The floor is the ``boot_bytes`` class in the ratchet baseline: growth past it
is a breach, shrink is free. The floor is seeded from your own repository on
first adoption; the kit ships no size target.
"""
from __future__ import annotations

from pathlib import Path

from .gate import BREACH, CANNOT, CLEAR, Reading
from .ratchet import Count

BOOT_FILES = ("AGENTS.md", "CLAUDE.md")
DETECTOR = "boot_bytes@1"


def boot_bytes(root: Path, name: str, overrides: dict | None = None):
    """Return (bytes or None, error). overrides maps a boot file to planned text (None = absent)."""
    if overrides is not None and name in overrides:
        text = overrides[name]
        return (None, "") if text is None else (text.encode("utf-8"), "")
    p = Path(root) / name
    if not p.exists():
        return None, ""
    try:
        return p.read_bytes(), ""
    except OSError as exc:
        return None, f"{name}: {exc}"


def measure(root: Path, overrides: dict | None = None) -> dict:
    files, total_bytes, total_chars, errors = {}, 0, 0, []
    for name in BOOT_FILES:
        data, err = boot_bytes(root, name, overrides)
        if err:
            errors.append(err)
            continue
        if data is None:
            continue
        chars = len(data.decode("utf-8", errors="replace"))
        files[name] = {"bytes": len(data), "est_tokens_chars_div_4": chars // 4}
        total_bytes += len(data)
        total_chars += chars
    return {"files": files, "bytes": total_bytes,
            "est_tokens_chars_div_4": total_chars // 4, "errors": errors}


def count(root: Path, overrides: dict | None = None) -> Count:
    m = measure(root, overrides)
    if m["errors"]:
        return Count(None, DETECTOR, reason="; ".join(m["errors"]))
    if not m["files"]:
        return Count(None, DETECTOR, population=0, reason="no AGENTS.md or CLAUDE.md at the root")
    return Count(m["bytes"], DETECTOR, population=len(m["files"]))


def reading(root: Path, baseline: dict | None, problem: str = "") -> Reading:
    m = measure(root)
    c = count(root)
    if c.value is None:
        return Reading("boot_size", CANNOT, f"boot files not measured: {c.reason}")
    detail = {"bytes": m["bytes"], "est_tokens_chars_div_4": m["est_tokens_chars_div_4"],
              "files": m["files"]}
    if baseline is None:
        return Reading("boot_size", CANNOT, f"no floor to compare against: {problem}",
                       "run python3 -m sdlc.ratchet <target> --update", detail)
    base = baseline.get("classes", {}).get("boot_bytes")
    if base is None:
        return Reading("boot_size", CANNOT, "the baseline has no boot_bytes floor",
                       "run python3 -m sdlc.ratchet <target> --update", detail)
    if base.get("detector") != DETECTOR:
        return Reading("boot_size", CANNOT,
                       f"floor taken by detector {base.get('detector')}, current is {DETECTOR}",
                       "re-seed with python3 -m sdlc.ratchet <target> --update", detail)
    floor = int(base["count"])
    detail["floor"] = floor
    est = m["est_tokens_chars_div_4"]
    if m["bytes"] > floor:
        return Reading("boot_size", BREACH,
                       f"{m['bytes']} bytes against a floor of {floor} (about {est} tokens, chars/4)",
                       "shrink the boot files, or acknowledge with python3 -m sdlc.ratchet <target> "
                       "--ack boot_bytes --reason \"...\"", detail)
    return Reading("boot_size", CLEAR,
                   f"{m['bytes']} bytes against a floor of {floor} (about {est} tokens, chars/4)", "", detail)
