# SPDX-License-Identifier: MIT
"""Run one tool: ``python3 -m sdlc <tool> [args]``.

Tools:
  doctor   grade an adopted repository: one line per check
  gate     the minimal push gate: doctor plus the test command
  ratchet  shrink is free, growth is red
  labels   print the memory labels to create
  infer    print what the kit can infer about a repository
  digest   what landed on the default branch, with "Needs you" at the top

Each also runs as ``python3 -m sdlc.<tool>``. To adopt the kit in a repository, run adopt.py.
"""
from __future__ import annotations

import importlib
import sys

TOOLS = ("doctor", "gate", "ratchet", "labels", "infer", "digest")


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] not in TOOLS:
        print(__doc__)
        return 0 if (not argv or argv[0] in ("-h", "--help")) else 2
    return importlib.import_module(f"sdlc.{argv[0]}").main(argv[1:])


if __name__ == "__main__":
    sys.exit(main())
