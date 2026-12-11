# SPDX-License-Identifier: MIT
"""The self-describing edition record, ``.sdlc/edition.json``.

Written by adopt.py beside every install, so "which version am I on, and has
anything changed since?" is answered from the repository, never from memory.
The record is a pure function of its inputs (no wall clock), so a re-run
that changes nothing writes the same bytes. It never holds an absolute path:
the project root is recorded as ".", and any string naming the root is
rewritten relative to it, because the record is committed and a path on one
machine names its owner and means nothing on another.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

from . import __version__

SCHEMA = "sdlc.edition.v1"
EDITION_REL = ".sdlc/edition.json"
KIT_ROOT = Path(__file__).resolve().parent.parent


def sha256(data: bytes | str) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def kit_identity(kit_root: Path = KIT_ROOT) -> dict:
    """The kit's edition and, when the kit is a git checkout, its commit."""
    edition, ed_source = "", ""
    for name in ("VERSION", "EDITION"):
        ed_file = kit_root / name
        if ed_file.exists():
            first = ed_file.read_text(encoding="utf-8").strip().splitlines()
            edition = first[0].strip() if first else ""
            ed_source = f"from the kit's {name} file"
        if edition:
            break
    if not edition:
        edition, ed_source = __version__, "from sdlc.__version__"
    commit = None
    try:
        # Only the kit's own checkout counts: a kit vendored inside another
        # repository would otherwise report that repository's HEAD.
        cp = subprocess.run(["git", "-C", str(kit_root), "rev-parse", "--show-toplevel", "HEAD"],
                            capture_output=True, text=True, timeout=30, check=False)
        lines = cp.stdout.split()
        if cp.returncode == 0 and len(lines) == 2 and Path(lines[0]).resolve() == Path(kit_root).resolve():
            commit = lines[1]
    except (OSError, subprocess.SubprocessError):
        commit = None
    out = {"edition": edition, "edition_source": ed_source}
    if commit:
        out.update(commit=commit, commit_source="from git rev-parse HEAD in the kit")
    else:
        out.update(commit=None, commit_reason="the kit is not its own git checkout")
    return out


def _relative(obj, roots: list[str]):
    """Rewrite every string that names a root so it reads relative to it."""
    if isinstance(obj, str):
        for r in roots:
            obj = obj.replace(r + "/", "./").replace(r, ".")
        return obj
    if isinstance(obj, list):
        return [_relative(x, roots) for x in obj]
    if isinstance(obj, dict):
        return {k: _relative(v, roots) for k, v in obj.items()}
    return obj


def build(*, kit: dict, upstream_bytes: bytes, overlay_bytes: bytes | None, rule_ids: list,
          keep_ids: list, anchors: dict, inferred: dict, files: dict, proposed: list, skipped: list,
          root: Path | None = None) -> dict:
    roots = []
    if root is not None:
        for r in {str(Path(root)), str(Path(root).resolve())}:
            if len(r) > 1:
                roots.append(r)
        roots.sort(key=len, reverse=True)
    return _relative(_record(kit=kit, upstream_bytes=upstream_bytes, overlay_bytes=overlay_bytes,
                             rule_ids=rule_ids, keep_ids=keep_ids, anchors=anchors, inferred=inferred,
                             files=files, proposed=proposed, skipped=skipped), roots)


def _record(*, kit: dict, upstream_bytes: bytes, overlay_bytes: bytes | None, rule_ids: list,
            keep_ids: list, anchors: dict, inferred: dict, files: dict, proposed: list, skipped: list) -> dict:
    return {
        "schema": SCHEMA,
        "kit": kit,
        "rules": {
            "upstream_sha256": sha256(upstream_bytes),
            "overlay_sha256": sha256(overlay_bytes) if overlay_bytes is not None else None,
            "ids": list(rule_ids),
            "keep": list(keep_ids),
            "anchors": dict(sorted(anchors.items())),
        },
        # project_root is machine-specific, so the record keeps only its source
        "inferred": {k: ({"value": ".", "source": v.source} if k == "project_root" and v.is_set else v.as_dict())
                     for k, v in inferred.items()},
        "files": {p: sha256(c) for p, c in sorted(files.items())},
        "proposed": sorted(proposed),
        "skipped": list(skipped),
    }


def dumps(record: dict) -> str:
    return json.dumps(record, indent=2, sort_keys=True) + "\n"


def load(root: Path) -> tuple[dict | None, str]:
    p = Path(root) / EDITION_REL
    if not p.exists():
        return None, f"no {EDITION_REL} (this repository has not been adopted)"
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return None, f"{EDITION_REL} unreadable: {exc}"
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        return None, f"{EDITION_REL} schema is not {SCHEMA}"
    return data, ""
