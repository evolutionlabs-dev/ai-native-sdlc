# SPDX-License-Identifier: MIT
"""Memory labels for the issue tracker: state/*, type/*, priority/*, risk/*, area/*.

Labels are memory: open issues are working memory, closed issues are what was
learned, and labels make both searchable. adopt.py never calls an issue
tracker (it makes no network call), so this module only prints the commands
a person or an agent with tracker access can run. area/* labels name parts of
your system, which nothing can infer, so the kit ships none.

The printed commands use the GitHub CLI (`gh`), a binding: for any other
tracker the label list is printed instead, to create by hand. The commands
never overwrite: a label that already exists makes its command fail, and
your label is kept.

Usage:  python3 -m sdlc.labels <target>
"""
from __future__ import annotations

import shlex
import sys

LABELS = (
    ("state/in-progress", "fbca04", "Claimed: someone is working on it now"),
    ("state/blocked", "b60205", "Waiting on something named in the thread"),
    ("state/needs-human-decision", "d93f0b", "Stop: a person must decide before work continues"),
    ("type/bug", "d73a4a", "Something does not work as recorded"),
    ("type/feature", "a2eeef", "New capability"),
    ("type/chore", "cfd3d7", "Maintenance with no behaviour change"),
    ("type/docs", "0075ca", "Documentation only"),
    ("priority/now", "b60205", "Drop other work"),
    ("priority/next", "d93f0b", "Queued next"),
    ("priority/later", "fef2c0", "Worth doing, not soon"),
    ("risk/data-loss", "5319e7", "Could lose or corrupt data: take care"),
    ("risk/security", "5319e7", "Touches secrets, access or exposure: take care"),
    ("risk/cost", "5319e7", "Could run up a bill: take care"),
)
FAMILIES = ("state", "type", "priority", "risk", "area")


def commands(remote: str | None) -> tuple[list[str], str]:
    """Return (commands, skip_reason). skip_reason is '' when commands apply."""
    if not remote:
        return [], "no remote is set, so there is no tracker to label"
    if "github.com" not in remote:
        return [], f"the remote {remote} is not GitHub; create these labels in your tracker by hand"
    out = [f"gh label create {shlex.quote(n)} --color {c} --description {shlex.quote(d)}"
           for n, c, d in LABELS]
    return out, ""


def main(argv: list[str] | None = None) -> int:
    from .infer import infer

    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    remote = infer(argv[0] if argv else ".")["remote"]
    cmds, why = commands(remote.value)
    if why:
        print(f"skipped: {why}")
        for n, _, d in LABELS:
            print(f"  {n}: {d}")
        return 0
    print("\n".join(cmds))
    return 0


if __name__ == "__main__":
    sys.exit(main())
