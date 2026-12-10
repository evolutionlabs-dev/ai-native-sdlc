# SPDX-License-Identifier: MIT
"""Run one tool: ``python3 -m sdlc <tool> [args]``.

Tools: doctor, gate, ratchet, labels, infer. Each also runs as
``python3 -m sdlc.<tool>``. To adopt the kit in a repository, run adopt.py.
"""
from __future__ import annotations

import importlib
import sys

TOOLS = ("doctor", "gate", "ratchet", "labels", "infer")


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] not in TOOLS:
        print(__doc__)
        return 0 if (not argv or argv[0] in ("-h", "--help")) else 2
    return importlib.import_module(f"sdlc.{argv[0]}").main(argv[1:])


if __name__ == "__main__":
    sys.exit(main())
