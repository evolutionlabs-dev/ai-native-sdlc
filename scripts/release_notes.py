#!/usr/bin/env python3
"""release_notes.py: print one version's section of CHANGELOG.md.

The release workflow uses it for the notes of a GitHub Release, and to
refuse a tag that does not match VERSION.

    python scripts/release_notes.py                # the section for VERSION
    python scripts/release_notes.py 3.0.0          # the section for 3.0.0
    python scripts/release_notes.py --tag v3.0.0   # also: the tag must be v + VERSION

The section is everything under the `## <version>` heading, up to the next
`## ` heading, without the heading itself. A heading that still says
"unreleased" is refused, since a release must not say it is unreleased;
`--allow-unreleased` lets you preview it.

Exit 0 prints the notes. Exit 1 is a breach: the tag does not match, or the
section is missing, empty or unreleased. Exit 2 is cannot-measure: VERSION
or CHANGELOG.md cannot be read. Stdlib only.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SEMVER_RE = re.compile(r"\d+\.\d+\.\d+")


def section(changelog: str, version: str) -> tuple[str, str] | None:
    """(heading, body) for the version, or None when no heading names it."""
    lines = changelog.splitlines()
    head = re.compile(r"^## v?" + re.escape(version) + r"(?![\w.])")
    for i, line in enumerate(lines):
        if head.match(line):
            body = []
            for nxt in lines[i + 1:]:
                if nxt.startswith("## "):
                    break
                body.append(nxt)
            return line, "\n".join(body).strip("\n")
    return None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Print one version's section of CHANGELOG.md.")
    ap.add_argument("version", nargs="?", help="X.Y.Z (default: the VERSION file)")
    ap.add_argument("--tag", help="a release tag; it must equal v + VERSION")
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent), help="kit tree")
    ap.add_argument("--allow-unreleased", action="store_true", help="print a section still marked unreleased")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()

    vfile = root / "VERSION"
    if not vfile.is_file():
        print("release_notes: cannot-measure: VERSION is missing", file=sys.stderr)
        return 2
    current = vfile.read_text(encoding="utf-8").strip()
    if args.tag is not None and args.tag != f"v{current}":
        print(f"release_notes: breach: tag {args.tag!r} is not v{current} (from VERSION)", file=sys.stderr)
        return 1
    version = args.version or current
    if not SEMVER_RE.fullmatch(version):
        print(f"release_notes: breach: {version!r} is not X.Y.Z", file=sys.stderr)
        return 1

    clog = root / "CHANGELOG.md"
    if not clog.is_file():
        print("release_notes: cannot-measure: CHANGELOG.md is missing", file=sys.stderr)
        return 2
    found = section(clog.read_text(encoding="utf-8"), version)
    if found is None:
        print(f"release_notes: breach: CHANGELOG.md has no '## {version}' section", file=sys.stderr)
        return 1
    heading, body = found
    if not body.strip():
        print(f"release_notes: breach: the {version} section of CHANGELOG.md is empty", file=sys.stderr)
        return 1
    if "unreleased" in heading.lower() and not args.allow_unreleased:
        print(f"release_notes: breach: the {version} heading still says unreleased: {heading.strip()!r}",
              file=sys.stderr)
        return 1
    print(body)
    return 0


if __name__ == "__main__":
    sys.exit(main())
