#!/usr/bin/env python3
"""kit_check.py: the kit's own gates, run on the kit itself.

The kit says a gate has three states and that a gate that cannot fail is
worse than none. This script holds the kit to that. Each check prints one
of:

    CLEAR           the check looked and found nothing wrong
    BREACH          the check looked and found a defect (listed)
    CANNOT-MEASURE  the check could not look (an input is missing, or
                    there was nothing to look at)

CANNOT-MEASURE is never CLEAR. The exit code is non-zero on any BREACH or
CANNOT-MEASURE; `--allow-cannot-measure` relaxes only the latter. A check
that does not apply to this tree reads SKIPPED, says why, and is never
counted as clear. The em-dash count is informational (INFO) and never
changes the exit code.

Stdlib only. Usage:

    python scripts/kit_check.py [--root DIR] [--only NAME[,NAME]] [--json]
                                [--allow-cannot-measure]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

CLEAR = "CLEAR"
BREACH = "BREACH"
CANNOT = "CANNOT-MEASURE"
SKIPPED = "SKIPPED"
INFO = "INFO"

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".venv", "venv", "node_modules", ".ruff_cache"}
BINARY_SUFFIXES = {".zip", ".pdf", ".png", ".jpg", ".jpeg", ".gif", ".ico", ".pyc", ".whl", ".gz", ".tar"}

# 3 core routines and 4 in modules: 7 in all.
CORE_ROUTINES = ["lane", "coordinator", "end-of-day"]
MODULE_ROUTINES = {"succession": ["succession"], "done": ["morning", "ship-and-verify"],
                   "quality": ["manager-pre-push-review"]}
ROUTINES = CORE_ROUTINES + [r for rs in MODULE_ROUTINES.values() for r in rs]
LAYER_ALLOW = {"how to read this file", "read this first", "closing note"}
LAYER_VALUES = ("invariant", "contract", "binding", "capability")
PLACEHOLDER_ALLOW = {"PLACEHOLDER"}  # the generic name the docs use to talk about placeholders
SCRUB_FILE = "scripts/scrub_terms.sha256"
RULES_FILE = "sdlc/rules/upstream.yaml"
BRIEF_FILE = "templates/AGENTS.md"
MODULES_DIR = "templates/modules"
CORE_MAX_BYTES = 10240  # 10 KB: the boot cost every session pays, which wrapping cannot shrink
WRAP_MAX = 80
CORE_MAX_PLACEHOLDERS = 6
INSTALLED_DOCS = "docs/ai-native-sdlc/"  # where install.py puts the kit's docs/ in a target
STATEMENTS = ["CONSTRUCTOR", "HYPERGRAPH", "STATUS", "ATTENTION", "ADJACENCY", "HISTORY", "WATCH",
              "OUTPUT", "DELTA", "REPLAY", "EXPANSION", "STOP", "MEASURES", "BOUNDARY", "CLOSURE"]
EM_DASH = chr(0x2014)

NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
}

# Built from pieces so this file does not trip its own vocabulary check.
_QB = "q" "b"
_QUARTER = "quarter" "back"
# A line that must name a retired term on purpose (say, a migration that
# renames an old file) carries this marker and is skipped, visibly.
ALLOW_MARK = "kit-check: allow-retired-term"
VOCAB_RE = re.compile(r"(?i)%s|\bsub[- ]?%ss?\b" % (_QUARTER, _QB))

TOKEN_RE = re.compile(r"[a-z0-9]+(?:[.-][a-z0-9]+)*")
# A kit placeholder. ${{ ... }} is a GitHub Actions expression (templates/ci/), never one.
PLACEHOLDER_RE = re.compile(r"(?<!\$)\{\{([A-Z][A-Z0-9_]*)\}\}")
SEMVER_RE = re.compile(r"\d+\.\d+\.\d+")


@dataclass
class Result:
    name: str
    status: str
    reason: str
    details: list[str] = field(default_factory=list)


# ---------------------------------------------------------------- helpers

def read_text(path: Path) -> str | None:
    """UTF-8 text of a file, or None when it is binary or unreadable."""
    if path.suffix.lower() in BINARY_SUFFIXES:
        return None
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if b"\x00" in data:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def repo_files(root: Path) -> list[Path]:
    """Every file in the tree, sorted, skipping VCS and cache folders."""
    out: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            out.append(Path(dirpath) / name)
    return out


def text_files(root: Path) -> list[tuple[Path, str]]:
    out = []
    for p in repo_files(root):
        t = read_text(p)
        if t is not None:
            out.append((p, t))
    return out


def rel(root: Path, p: Path) -> str:
    return p.relative_to(root).as_posix()


def strip_code(text: str) -> str:
    """Blank out fenced code blocks and inline code spans, keeping line count."""
    lines = text.split("\n")
    out = []
    fenced = False
    for line in lines:
        if line.lstrip().startswith("```") or line.lstrip().startswith("~~~"):
            fenced = not fenced
            out.append("")
            continue
        out.append("" if fenced else re.sub(r"`[^`]*`", "", line))
    return "\n".join(out)


def module_briefs(root: Path) -> tuple[list[str], str]:
    """(rel paths of every templates/modules/<name>/brief.md, '' or why they cannot be read)."""
    mdir = root / MODULES_DIR
    if not mdir.is_dir():
        return [], f"{MODULES_DIR}/ is missing, so the module briefs cannot be checked"
    briefs = sorted(rel(root, d / "brief.md") for d in mdir.iterdir() if d.is_dir() and (d / "brief.md").is_file())
    if not briefs:
        return [], f"{MODULES_DIR}/ holds no <name>/brief.md to check"
    return briefs, ""


def brief_line(text: str, label: str) -> str:
    m = re.search(r"^\*\*%s:\*\*\s*(.+?)\s*$" % re.escape(label), text, re.M)
    return m.group(1) if m else ""


# ---------------------------------------------------------------- 1 version

def check_version(root: Path) -> Result:
    name = "version"
    vfile = root / "VERSION"
    if not vfile.is_file():
        return Result(name, CANNOT, "VERSION file is missing")
    version = vfile.read_text(encoding="utf-8").strip()
    if not SEMVER_RE.fullmatch(version):
        return Result(name, BREACH, f"VERSION does not hold a plain X.Y.Z version: {version!r}")

    problems: list[str] = []
    missing: list[str] = []

    readme = root / "README.md"
    if not readme.is_file():
        missing.append("README.md")
    else:
        m = re.search(r"\bVersion\s+v?(\d+\.\d+\.\d+)", readme.read_text(encoding="utf-8"))
        if not m:
            missing.append("README.md has no 'Version X.Y.Z' line")
        elif m.group(1) != version:
            problems.append(f"README says Version {m.group(1)}, VERSION says {version}")

    changelog = root / "CHANGELOG.md"
    if not changelog.is_file():
        missing.append("CHANGELOG.md")
    else:
        top = None
        for line in changelog.read_text(encoding="utf-8").splitlines():
            if line.startswith("## "):
                top = line
                break
        if top is None:
            missing.append("CHANGELOG.md has no '## ' heading")
        else:
            m = SEMVER_RE.search(top)
            if not m:
                problems.append(f"top CHANGELOG heading names no version: {top.strip()!r}")
            elif m.group(0) != version:
                problems.append(f"top CHANGELOG heading is {m.group(0)}, VERSION says {version}")

    dist = root / "dist"
    expected_zip = f"ai-native-sdlc-{version}.zip"
    dist_skipped = False
    if not dist.is_dir():
        if (root / ".git").exists():
            missing.append("dist/ folder")
        else:
            dist_skipped = True  # an unpacked release carries no dist/; the dist half does not apply
    else:
        names = sorted(p.name for p in dist.iterdir() if p.is_file() and not p.name.startswith("."))
        if expected_zip not in names:
            problems.append(f"dist/{expected_zip} is missing (run scripts/build_dist.py)")
        if "SHA256SUMS" not in names:
            problems.append("dist/SHA256SUMS is missing (run scripts/build_dist.py)")
        for n in names:
            if n in (expected_zip, "SHA256SUMS"):
                continue
            vs = SEMVER_RE.findall(n)
            if any(v != version for v in vs):
                problems.append(f"dist/{n} carries another version; a maintainer must git rm it")
            else:
                problems.append(f"dist/{n} is not a release file this version builds")
        sums = dist / "SHA256SUMS"
        if sums.is_file():
            for line in sums.read_text(encoding="utf-8").splitlines():
                parts = line.split()
                if len(parts) != 2:
                    continue
                digest, fname = parts[0], parts[1].lstrip("*")
                target = dist / fname
                if not target.is_file():
                    problems.append(f"SHA256SUMS lists {fname}, which is not in dist/")
                elif hashlib.sha256(target.read_bytes()).hexdigest() != digest:
                    problems.append(f"SHA256SUMS does not match dist/{fname}")

    if problems:
        return Result(name, BREACH, f"{len(problems)} disagreement(s) with VERSION {version}", problems + missing)
    if missing:
        return Result(name, CANNOT, "could not read every version source", missing)
    if dist_skipped:
        return Result(name, CLEAR, f"VERSION, README and CHANGELOG agree on {version}; "
                                   "dist/ not checked (an unpacked release carries none; clone only)")
    return Result(name, CLEAR, f"VERSION, README, CHANGELOG and dist agree on {version}")


# ---------------------------------------------------------------- 2 layers

LAYER_RE = re.compile(r"^\*\*Layer:\*\*\s*(%s)\b" % "|".join(LAYER_VALUES), re.I)


def brief_sections(text: str) -> list[tuple[int, str, str, str | None, list[str]]]:
    """(line number, '##' or '###', heading, layer or None, the 4 lines below) per heading, outside fences."""
    lines = text.splitlines()
    out = []
    fenced = False
    for i, line in enumerate(lines):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        if fenced:
            continue
        m = re.match(r"^(#{2,3}) (.+?)\s*$", line)
        if not m:
            continue
        window = lines[i + 1:i + 5]
        layer = None
        for w in window:
            lm = LAYER_RE.match(w.strip())
            if lm:
                layer = lm.group(1).lower()
                break
        out.append((i + 1, m.group(1), m.group(2).strip(), layer, window))
    return out


def check_layers(root: Path) -> Result:
    """Every ## and ### rule heading in the core brief and in every module brief carries a layer."""
    name = "layers"
    path = root / BRIEF_FILE
    if not path.is_file():
        return Result(name, CANNOT, "templates/AGENTS.md is missing")
    briefs, why = module_briefs(root)
    if why:
        return Result(name, CANNOT, why)
    rules = 0
    core_rules = 0
    problems = []
    for r in [BRIEF_FILE] + briefs:
        text = (root / r).read_text(encoding="utf-8")
        if r != BRIEF_FILE:
            mod = r.split("/")[-2]
            first = next((l.strip() for l in text.splitlines() if l.strip()), "")
            if first != f"# Module: {mod}":
                problems.append(f"{r}:1 opens with {first!r}, not '# Module: {mod}'")
            for label in ("Adds", "You need it when"):
                if not brief_line(text, label):
                    problems.append(f"{r} has no '**{label}:**' line")
        for lineno, level, heading, layer, window in brief_sections(text):
            if heading.lower().rstrip(".:") in LAYER_ALLOW:
                continue
            rules += 1
            core_rules += r == BRIEF_FILE
            if layer is None:
                bad = [w.strip() for w in window if w.strip().lower().startswith("**layer:**")]
                why = f"has a Layer line with an unknown value: {bad[0]!r}" if bad else "has no **Layer:** line within 4 lines"
                problems.append(f"{r}:{lineno} '{level} {heading}' {why}")
    for d in sorted((root / MODULES_DIR).iterdir()):
        if d.is_dir() and not (d / "brief.md").is_file():
            problems.append(f"{rel(root, d)}/ has no brief.md")
    if core_rules == 0:
        return Result(name, CANNOT, "templates/AGENTS.md has no rule headings to check")
    scope = f"the core and {len(briefs)} module brief(s)"
    if problems:
        return Result(name, BREACH, f"{len(problems)} problem(s) in {rules} rules across {scope}", problems)
    return Result(name, CLEAR, f"all {rules} rules across {scope} carry a layer; every module brief opens "
                               "with its name, Adds and You need it when")


# ---------------------------------------------------------------- 3 placeholders

def table_placeholders(text: str) -> set[str]:
    """Placeholder names in the first column of every markdown table row, outside fences."""
    out: set[str] = set()
    for line in strip_fences(text).splitlines():
        cells = line.strip().split("|")
        if len(cells) < 3 or not line.strip().startswith("|"):
            continue
        out.update(PLACEHOLDER_RE.findall(cells[1]))
    return out


def check_placeholders(root: Path) -> Result:
    name = "placeholders"
    templates = root / "templates"
    guide = root / "docs" / "getting-started.md"
    missing = []
    if not templates.is_dir():
        missing.append("templates/")
    if not guide.is_file():
        missing.append("docs/getting-started.md")
    if missing:
        return Result(name, CANNOT, "missing input: " + ", ".join(missing))

    used: dict[str, str] = {}
    for p, t in text_files(templates):
        for lineno, line in enumerate(t.splitlines(), 1):
            for m in PLACEHOLDER_RE.finditer(line):
                used.setdefault(m.group(1), f"{rel(root, p)}:{lineno}")
    documented = table_placeholders(guide.read_text(encoding="utf-8"))
    problems = []
    if used and not documented:
        problems.append("docs/getting-started.md has no placeholder table (a row whose first column names a "
                        "placeholder)")
    for ph in sorted(used):
        if ph in PLACEHOLDER_ALLOW or not documented:
            continue
        if ph not in documented:
            problems.append(f"{{{{{ph}}}}} (first used at {used[ph]}) has no row in the placeholder table "
                            "in docs/getting-started.md")

    # Outside templates/ and docs/: an unresolved placeholder is an accident,
    # except in inline code or fenced examples in the three top-level prose
    # files, in Python source (code that fills placeholders names them), in
    # the toolchain's own template folders and *.tmpl files, and in test
    # fixtures.
    example_files = {"README.md", "CHANGELOG.md", "CONTRIBUTING.md"}
    for p, t in text_files(root):
        r = rel(root, p)
        if (r.startswith(("templates/", "docs/", "dist/", "tests/fixtures/"))
                or "/templates/" in r or p.suffix in (".py", ".tmpl")):
            continue
        body = strip_code(t) if r in example_files else t
        for lineno, line in enumerate(body.splitlines(), 1):
            for m in PLACEHOLDER_RE.finditer(line):
                problems.append(f"{r}:{lineno} has an unresolved {{{{{m.group(1)}}}}}")

    if problems:
        return Result(name, BREACH, f"{len(problems)} placeholder problem(s)", problems)
    if not used:
        return Result(name, CLEAR, "templates use no placeholders; none stray outside templates/ and docs/")
    return Result(name, CLEAR, f"{len(used)} placeholder(s) in templates/ each have a row in the "
                               "getting-started table; none stray outside templates/ and docs/")


# ---------------------------------------------------------------- 4 links

LINK_RE = re.compile(r"!?\[[^\]\n]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
REF_RE = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*<?(\S+?)>?(?:\s+.*)?$")
EXTERNAL_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


BACKTICK_MD_RE = re.compile(r"`([A-Za-z0-9_.][A-Za-z0-9_./-]*\.md)`")


def strip_fences(text: str) -> str:
    """Blank out fenced code blocks only, keeping line count and inline code."""
    out, fenced = [], False
    for line in text.split("\n"):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            out.append("")
            continue
        out.append("" if fenced else line)
    return "\n".join(out)


def _path_candidates(root: Path, src: Path, r: str, path_part: str, backticked: bool) -> list[Path]:
    templates = root / "templates"
    if path_part.startswith("/"):
        return [root / path_part.lstrip("/")]
    cands = [src.parent / path_part]
    if r.startswith("templates/"):
        # Template files land at the adopter's repo root, so a path may be
        # relative to templates/ as an install root.
        cands.append(templates / path_part)
    if path_part.startswith(INSTALLED_DOCS + "modules/"):
        # install.py puts templates/modules/<name>/brief.md at docs/ai-native-sdlc/modules/<name>.md.
        stem = Path(path_part).stem
        cands.append(root / MODULES_DIR / stem / "brief.md")
    elif path_part.startswith(INSTALLED_DOCS):
        # install.py copies the kit's docs/ to docs/ai-native-sdlc/.
        cands.append(root / "docs" / path_part[len(INSTALLED_DOCS):])
    if r.startswith(MODULES_DIR + "/") and r.endswith("/brief.md"):
        # An installed module brief sits in docs/ai-native-sdlc/modules/, beside the guides' folder.
        cands.append(Path(os.path.normpath(root / "docs" / "modules" / path_part)))
    if backticked:
        # Prose names files by their path in the kit or in an installed
        # repository; a bare routine name means its routine file.
        cands += [root / path_part, templates / path_part]
        if path_part == "docs/standing-orders.md":
            # install.py writes templates/standing-orders.md there as a stub.
            cands.append(templates / "standing-orders.md")
        if "/" not in path_part:
            cands.append(templates / ".claude" / "commands" / path_part)
            cands += sorted((root / MODULES_DIR).glob("*/commands/" + path_part))
    return cands


def check_links(root: Path) -> Result:
    name = "links"
    md = [(p, t) for p, t in text_files(root) if p.suffix.lower() == ".md"]
    if not md:
        return Result(name, CANNOT, "no markdown files to check")
    broken, external = [], []
    checked = 0
    for p, t in md:
        r = rel(root, p)
        if r.startswith("dist/"):
            continue
        body = strip_code(t)
        prose = strip_fences(t) if r.startswith(("docs/", "templates/")) else ""
        prose_lines = prose.splitlines()
        for lineno, line in enumerate(body.splitlines(), 1):
            targets = [(m.group(1), False) for m in LINK_RE.finditer(line)]
            m = REF_RE.match(line)
            if m:
                targets.append((m.group(1), False))
            # A line naming a {{PLACEHOLDER}} gives an example value the adopter
            # chooses (the getting-started table), not a file the kit ships.
            if lineno <= len(prose_lines) and "{{" not in prose_lines[lineno - 1]:
                targets += [(m.group(1), True) for m in BACKTICK_MD_RE.finditer(prose_lines[lineno - 1])]
            for target, backticked in targets:
                if EXTERNAL_RE.match(target):
                    external.append(f"{r}:{lineno} {target}")
                    continue
                path_part = target.split("#", 1)[0].split("?", 1)[0]
                if not path_part or "{{" in target:
                    continue  # same-page anchor, or a link the adopter fills in
                checked += 1
                if not any(c.exists() for c in _path_candidates(root, p, r, path_part, backticked)):
                    broken.append(f"{r}:{lineno} -> {target}" + ("  (backticked path)" if backticked else ""))
    details = broken + [f"external (listed, not fetched): {e}" for e in external]
    if broken:
        return Result(name, BREACH, f"{len(broken)} broken relative link(s) or path(s) of {checked}; "
                                    f"{len(external)} external listed", details)
    if checked == 0:
        return Result(name, CANNOT, f"no relative link or path to check in {len(md)} markdown file(s); "
                                    "zero checked proves nothing", details)
    return Result(name, CLEAR, f"{checked} relative link(s) and path(s) resolve; {len(external)} external listed, "
                               "not fetched", details)


# ---------------------------------------------------------------- 5 vocabulary

def check_vocabulary(root: Path) -> Result:
    name = "vocabulary"
    files = text_files(root)
    if not files:
        return Result(name, CANNOT, "no text files to check")
    hits = []
    history_re = re.compile(r"^##\s+\[?v?[12]\.")
    for p in repo_files(root):
        r = rel(root, p)
        if VOCAB_RE.search(r):
            hits.append(f"{r}: retired term in the file path")
    for p, t in files:
        r = rel(root, p)
        in_history = False
        for lineno, line in enumerate(t.splitlines(), 1):
            if r == "CHANGELOG.md" and line.startswith("## "):
                in_history = bool(history_re.match(line))
            if in_history or ALLOW_MARK in line:
                continue
            for m in VOCAB_RE.finditer(line):
                hits.append(f"{r}:{lineno}: {m.group(0)!r}")
    allowed = sum(t.count(ALLOW_MARK) for p, t in files if rel(root, p) != "scripts/kit_check.py")
    if hits:
        return Result(name, BREACH, f"{len(hits)} use(s) of a retired coordinator term", hits)
    if allowed > 0:
        return Result(name, CLEAR, f"no retired coordinator terms in {len(files)} text file(s); {allowed} line(s) carry the allow marker")
    return Result(name, CLEAR, f"no retired coordinator terms in {len(files)} text file(s)")


# ---------------------------------------------------------------- 6 em-dash

def check_emdash(root: Path) -> Result:
    name = "em-dash"
    counts = []
    for p, t in text_files(root):
        n = t.count(EM_DASH)
        if n:
            counts.append((n, rel(root, p)))
    total = sum(n for n, _ in counts)
    counts.sort(key=lambda c: (-c[0], c[1]))
    details = [f"{n:5d}  {r}" for n, r in counts]
    return Result(name, INFO, f"{total} em-dash(es) in {len(counts)} file(s) (informational, never a breach)", details)


# ---------------------------------------------------------------- 7 routines

COUNT_RE = re.compile(
    r"\b(%s|\d{1,2})\b((?:[\s-]+[A-Za-z-]+){0,3}?)[\s-]+(?:routines|rituals)\b" % "|".join(NUMBER_WORDS),
    re.I,
)


def routine_claims(text: str) -> list[tuple[int, str]]:
    """(number, 'core' | 'module' | 'total') for every 'N ... routines' phrase outside code."""
    flat = re.sub(r"\s+", " ", strip_code(text))
    out = []
    for m in COUNT_RE.finditer(flat):
        w = m.group(1).lower()
        middle = m.group(2).lower()
        kind = "core" if "core" in middle else "module" if "module" in middle else "total"
        out.append((int(w) if w.isdigit() else NUMBER_WORDS[w], kind))
    return out


def routine_counts(text: str) -> list[int]:
    return [n for n, _ in routine_claims(text)]


def check_routines(root: Path) -> Result:
    """3 core routines in templates/.claude/commands/, 4 in modules: 7, and the docs say 7."""
    name = "routines"
    cmd_dir = root / "templates" / ".claude" / "commands"
    if not cmd_dir.is_dir():
        return Result(name, CANNOT, "templates/.claude/commands/ is missing")
    if not (root / MODULES_DIR).is_dir():
        return Result(name, CANNOT, f"{MODULES_DIR}/ is missing, so the module routines cannot be counted")
    problems = []
    present = sorted(p.stem for p in cmd_dir.glob("*.md"))
    for r in CORE_ROUTINES:
        if r not in present:
            problems.append(f"templates/.claude/commands/{r}.md is missing (a core routine)")
    for s in present:
        if s not in CORE_ROUTINES:
            home = next((m for m, rs in MODULE_ROUTINES.items() if s in rs), None)
            where = f"; it belongs in {MODULES_DIR}/{home}/commands/" if home else ""
            problems.append(f"templates/.claude/commands/{s}.md is not one of the {len(CORE_ROUTINES)} core routines"
                            + where)
    found_modules = 0
    for mod, expected in MODULE_ROUTINES.items():
        mdir = root / MODULES_DIR / mod / "commands"
        have = sorted(p.stem for p in mdir.glob("*.md")) if mdir.is_dir() else []
        for r in expected:
            if r in have:
                found_modules += 1
            else:
                problems.append(f"{MODULES_DIR}/{mod}/commands/{r}.md is missing")
    for p in sorted((root / MODULES_DIR).glob("*/commands/*.md")):
        mod = p.parent.parent.name
        if p.stem not in MODULE_ROUTINES.get(mod, []):
            problems.append(f"{rel(root, p)} is not one of the {len(ROUTINES)} routines")
    for p in sorted(cmd_dir.glob("*.md")) + sorted((root / MODULES_DIR).glob("*/commands/*.md")):
        head = p.read_text(encoding="utf-8").split("\n", 3)
        if not (len(head) >= 3 and head[0] == "---" and head[1].startswith("description: ") and head[2] == "---"):
            problems.append(f"{rel(root, p)} does not open with front matter: '---', "
                            "'description: <one line>', '---' (tools read the description there)")
    expect = {"core": len(CORE_ROUTINES), "module": len(ROUTINES) - len(CORE_ROUTINES), "total": len(ROUTINES)}
    missing = []
    for doc in ("README.md", "docs/getting-started.md"):
        path = root / doc
        if not path.is_file():
            missing.append(f"{doc} is missing")
            continue
        claims = routine_claims(path.read_text(encoding="utf-8"))
        if not claims:
            missing.append(f"{doc} names no routine count")
            continue
        if not any(kind == "total" for _, kind in claims):
            problems.append(f"{doc} does not state the total, {len(ROUTINES)} routines")
        for n, kind in claims:
            if n != expect[kind]:
                what = {"core": "core routines", "module": "module routines", "total": "routines"}[kind]
                problems.append(f"{doc} names {n} {what}; the kit has {expect[kind]}")
    if problems:
        return Result(name, BREACH, f"{len(problems)} routine problem(s)", problems + missing)
    if missing:
        return Result(name, CANNOT, "could not read the routine count everywhere", missing)
    return Result(name, CLEAR, f"{len(CORE_ROUTINES)} core + {found_modules} in modules = {len(ROUTINES)} routine "
                               f"files; README and getting-started say {len(ROUTINES)}")


# ---------------------------------------------------------------- 7b core-size

def check_core_size(root: Path) -> Result:
    """The core brief stays at most 10,240 bytes and at most 6 distinct placeholders."""
    name = "core-size"
    path = root / BRIEF_FILE
    if not path.is_file():
        return Result(name, CANNOT, f"{BRIEF_FILE} is missing")
    data = path.read_bytes()
    size = len(data)
    names = sorted(set(PLACEHOLDER_RE.findall(data.decode("utf-8", "replace"))) - PLACEHOLDER_ALLOW)
    problems = []
    if size > CORE_MAX_BYTES:
        problems.append(f"{BRIEF_FILE} is {size} bytes; the core holds at most {CORE_MAX_BYTES} "
                        "(move a contract into a module)")
    if len(names) > CORE_MAX_PLACEHOLDERS:
        problems.append(f"{BRIEF_FILE} uses {len(names)} distinct placeholders; the core holds at most "
                        f"{CORE_MAX_PLACEHOLDERS}: " + ", ".join(names))
    summary = f"{size} bytes (max {CORE_MAX_BYTES}), {len(names)} placeholders (max {CORE_MAX_PLACEHOLDERS})"
    if problems:
        return Result(name, BREACH, summary, problems)
    return Result(name, CLEAR, summary, ["placeholders: " + (", ".join(names) or "none")])


# ---------------------------------------------------------------- 7c wrap

def check_wrap(root: Path) -> Result:
    """No prose line in templates/**/*.md runs past 80 characters (fenced code and table rows excepted)."""
    name = "wrap"
    templates = root / "templates"
    if not templates.is_dir():
        return Result(name, CANNOT, "templates/ is missing")
    files = [(p, t) for p, t in text_files(templates) if p.suffix.lower() == ".md"]
    if not files:
        return Result(name, CANNOT, "templates/ holds no markdown to check")
    long_lines = []
    for p, t in files:
        prev = ""
        body = strip_fences(t).split("\n")
        front = 0  # front matter (--- ... ---) holds one-line YAML values; it is exempt
        if body and body[0] == "---":
            front = next((i + 1 for i, l in enumerate(body[1:], 1) if l == "---"), 0)
        for lineno, line in enumerate(body, 1):
            if lineno <= front:
                continue
            # A rewrap that drops the '>' turns the rest of a quote into stray indented text.
            if prev.startswith(">") and line.startswith(" ") and line.strip():
                long_lines.append(f"{rel(root, p)}:{lineno} continues a blockquote without its '>'")
            prev = line
            if line.lstrip().startswith("|"):
                continue
            if len(line) > WRAP_MAX:
                long_lines.append(f"{rel(root, p)}:{lineno} is {len(line)} characters")
    if long_lines:
        return Result(name, BREACH, f"{len(long_lines)} wrap problem(s) in {len(files)} template file(s)",
                      long_lines)
    return Result(name, CLEAR, f"every prose line in {len(files)} template file(s) is {WRAP_MAX} characters "
                               "or fewer (fences and table rows excepted); no blockquote lost its '>'")


# ---------------------------------------------------------------- 8 scrub

# Terms whose hash a dictionary guess could reverse (names, vendors, numbers)
# belong in a private list kept outside the repo. Point this variable (or
# --scrub-extra) at it; several paths are joined with os.pathsep.
SCRUB_EXTRA_ENV = "KIT_SCRUB_TERMS_EXTRA"
SCRUB_EXTRA: list[str] = []


def extra_scrub_paths() -> list[Path]:
    raw = list(SCRUB_EXTRA)
    env = os.environ.get(SCRUB_EXTRA_ENV, "")
    raw += [x for x in env.split(os.pathsep) if x.strip()]
    return [Path(x).expanduser() for x in raw]


def load_scrub_hashes(root: Path, path: Path | None = None) -> list[str] | None:
    path = path or root / SCRUB_FILE
    if not path.is_file():
        return None
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip().lower()
        if line and not line.startswith("#") and re.fullmatch(r"[0-9a-f]{64}", line):
            out.append(line)
    return out


def scan_ngrams(text: str, hashes: dict[str, int]) -> list[tuple[int, int]]:
    """(line, term index) for every 1-3 token n-gram whose hash is listed."""
    tokens: list[tuple[str, int]] = []
    for lineno, line in enumerate(text.lower().splitlines(), 1):
        for tok in TOKEN_RE.findall(line):
            tokens.append((tok, lineno))
    hits = []
    for i in range(len(tokens)):
        for n in (1, 2, 3):
            if i + n > len(tokens):
                break
            gram = " ".join(t for t, _ in tokens[i:i + n])
            h = hashlib.sha256(gram.encode("utf-8")).hexdigest()
            if h in hashes:
                hits.append((tokens[i][1], hashes[h]))
    return hits


def check_scrub(root: Path) -> Result:
    name = "scrub"
    listed = load_scrub_hashes(root)
    if listed is None:
        return Result(name, CANNOT, f"{SCRUB_FILE} is missing")
    if not listed:
        return Result(name, CANNOT, f"{SCRUB_FILE} holds no hashes")
    public_count = len(listed)
    extras = extra_scrub_paths()
    for xp in extras:
        more = load_scrub_hashes(root, xp)
        if not more:
            return Result(name, CANNOT, f"a private scrub list was named but could not be read: {xp}")
        listed = listed + [h for h in more if h not in listed]
    private_count = len(listed) - public_count
    hashes = {h: i + 1 for i, h in enumerate(listed)}
    # Self-test: the seeded canary (built from pieces, so this file does not
    # carry it whole) must be on the list and must be caught.
    canary = "zq-leak-" + "canary-0x5eed"
    if not scan_ngrams(f"self test {canary} line", hashes):
        return Result(name, CANNOT, "the seeded leak canary is not on the list, so the scrub cannot prove it can go red")
    files = text_files(root)
    hits = []
    scanned = 0
    for p, t in files:
        r = rel(root, p)
        if r == SCRUB_FILE:
            continue
        scanned += 1
        for lineno, idx in scan_ngrams(t, hashes):
            hits.append(f"{r}:{lineno}: never-public term #{idx}")
    # Also scan what the release zip ships.
    dist = root / "dist"
    if dist.is_dir():
        for z in sorted(dist.glob("*.zip")):
            try:
                with zipfile.ZipFile(z) as zf:
                    for info in sorted(zf.infolist(), key=lambda i: i.filename):
                        if info.is_dir():
                            continue
                        data = zf.read(info)
                        if b"\x00" in data:
                            continue
                        try:
                            t = data.decode("utf-8")
                        except UnicodeDecodeError:
                            continue
                        scanned += 1
                        for lineno, idx in scan_ngrams(t, hashes):
                            hits.append(f"{rel(root, z)}!{info.filename}:{lineno}: never-public term #{idx}")
            except zipfile.BadZipFile:
                hits.append(f"{rel(root, z)}: not a readable zip, so its contents were not scrubbed")
    if hits:
        return Result(name, BREACH, f"{len(hits)} never-public hit(s) in {scanned} file(s) scanned (terms not printed)", hits)
    scope = f"{public_count} public + {private_count} private hashed terms" if extras else \
        f"{public_count} public hashed terms (no private list named in {SCRUB_EXTRA_ENV})"
    return Result(name, CLEAR, f"{scanned} text file(s) scanned against {scope}; canary self-test caught")


# ---------------------------------------------------------------- 9 consistency

def _load_rules(root: Path):
    """The parsed rules file, via the kit's own reader (stdlib only)."""
    kit = Path(__file__).resolve().parent.parent
    if str(kit) not in sys.path:
        sys.path.insert(0, str(kit))
    from sdlc.render import load_data  # noqa: E402
    return load_data((root / RULES_FILE).read_text(encoding="utf-8"))


def check_consistency(root: Path) -> Result:
    """Every rule in the rules file mirrors a heading in the core or a module brief, at the same layer."""
    name = "consistency"
    missing = [f for f in (RULES_FILE, BRIEF_FILE) if not (root / f).is_file()]
    if missing:
        return Result(name, CANNOT, "missing input: " + ", ".join(missing))
    briefs, why = module_briefs(root)
    if why:
        return Result(name, CANNOT, why)
    try:
        data = _load_rules(root)
    except ValueError as exc:
        return Result(name, CANNOT, f"{RULES_FILE} could not be read: {exc}")
    rules = data.get("rules") if isinstance(data, dict) else None
    if not isinstance(rules, list) or not rules:
        return Result(name, CANNOT, f"{RULES_FILE} holds no rules to compare")
    sections: dict[str, list[tuple[str, int, str, str | None]]] = {}
    for r in [BRIEF_FILE] + briefs:
        seen = set()
        for lineno, level, heading, layer, _ in brief_sections((root / r).read_text(encoding="utf-8")):
            if heading not in seen:
                seen.add(heading)
                sections.setdefault(heading, []).append((r, lineno, level, layer))
    where = "the core or a module brief"
    problems, found = [], []
    for i, rule in enumerate(rules, 1):
        rid = rule.get("id", f"#{i}") if isinstance(rule, dict) else f"#{i}"
        if not isinstance(rule, dict):
            problems.append(f"rule {rid} is not a mapping")
            continue
        section = str(rule.get("section") or "").strip()
        layer = str(rule.get("layer") or "").strip().lower()
        if not section:
            problems.append(f"rule {rid!r} names no section: heading in {where}")
            continue
        if section not in sections:
            problems.append(f"rule {rid!r} mirrors '{section}', which is not a ## or ### heading in {BRIEF_FILE} "
                            f"or any {MODULES_DIR}/<name>/brief.md")
            continue
        hits = sections[section]
        if len(hits) > 1:
            problems.append(f"rule {rid!r} mirrors '{section}', which is a heading in {len(hits)} briefs: "
                            + ", ".join(f"{f}:{n}" for f, n, _, _ in hits))
            continue
        f, lineno, level, brief_layer = hits[0]
        if brief_layer is None:
            problems.append(f"rule {rid!r}: '{level} {section}' ({f}:{lineno}) has no valid Layer line")
        elif brief_layer != layer:
            problems.append(f"rule {rid!r} is {layer or 'unlabelled'} but '{level} {section}' "
                            f"({f}:{lineno}) is {brief_layer}")
        else:
            found.append(f"{rid}: {f}:{lineno} '{level} {section}' ({layer})")
    if problems:
        return Result(name, BREACH, f"{len(problems)} of {len(rules)} rule(s) disagree with the briefs",
                      problems + found)
    in_modules = sum(1 for d in found if f" {MODULES_DIR}/" in d)
    return Result(name, CLEAR, f"all {len(rules)} rules mirror a brief heading at the same layer "
                               f"({len(rules) - in_modules} in the core, {in_modules} in modules)", found)


# ---------------------------------------------------------------- 10 statements

STATEMENT_RE = re.compile(r"\b(%s)\b" % "|".join(STATEMENTS))


def brief_statement_list(text: str) -> list[str] | None:
    """The comma-separated run of statement-like names in the brief, or None."""
    flat = re.sub(r"\s+", " ", strip_code(text))
    best = None
    for m in re.finditer(r"\b[A-Z][A-Z-]{2,}(?:, (?:and )?[A-Z][A-Z-]{2,})+\b", flat):
        names = [n.replace("and ", "").strip() for n in m.group(0).split(",")]
        if any(n in STATEMENTS for n in names) and (best is None or len(names) > len(best)):
            best = names
    return best


def check_statements(root: Path) -> Result:
    """If anything names an Attention Factory statement, a brief (core or module) lists all 15, in order."""
    name = "statements"
    brief = root / BRIEF_FILE
    if not brief.is_file():
        return Result(name, CANNOT, f"{BRIEF_FILE} is missing, so the statement list cannot be read")
    naming = []
    for p, t in text_files(root):
        r = rel(root, p)
        if r.startswith("dist/") or r == "scripts/kit_check.py":
            continue
        if STATEMENT_RE.search(t):
            naming.append(r)
    if not naming:
        return Result(name, SKIPPED, "no file names an Attention Factory statement, so there is no list to hold")
    briefs, _ = module_briefs(root)
    got, where = None, None
    for r in [BRIEF_FILE] + briefs:
        lst = brief_statement_list((root / r).read_text(encoding="utf-8"))
        if lst is not None and (got is None or len(lst) > len(got)):
            got, where = lst, r
    details = [f"named in: {', '.join(naming)}"]
    if got is None:
        return Result(name, BREACH, f"{len(naming)} file(s) name a statement but no brief lists them "
                                    f"({BRIEF_FILE} lists none, nor does any module brief)", details)
    if got != STATEMENTS:
        extra = [n for n in got if n not in STATEMENTS]
        lost = [n for n in STATEMENTS if n not in got]
        if extra:
            details.append("not a statement: " + ", ".join(extra))
        if lost:
            details.append("missing: " + ", ".join(lost))
        if not extra and not lost:
            details.append("order differs: " + ", ".join(got))
        return Result(name, BREACH, f"{where} does not list exactly the 15 statements in order", details)
    return Result(name, CLEAR, f"{where} lists the 15 statements in order; named in {len(naming)} file(s)",
                  details)


# ---------------------------------------------------------------- driver

CHECKS = {
    "version": check_version,
    "layers": check_layers,
    "placeholders": check_placeholders,
    "links": check_links,
    "vocabulary": check_vocabulary,
    "em-dash": check_emdash,
    "routines": check_routines,
    "core-size": check_core_size,
    "wrap": check_wrap,
    "scrub": check_scrub,
    "consistency": check_consistency,
    "statements": check_statements,
}


def run_checks(root: Path, only: list[str] | None = None) -> list[Result]:
    root = Path(root).resolve()
    names = only or list(CHECKS)
    out = []
    for n in names:
        try:
            out.append(CHECKS[n](root))
        except Exception as exc:  # a crashed check could not look; never CLEAR
            out.append(Result(n, CANNOT, f"check crashed: {type(exc).__name__}: {exc}"))
    return out


def exit_code(results: list[Result], allow_cannot_measure: bool = False) -> int:
    for r in results:
        if r.status == BREACH:
            return 1
        if r.status == CANNOT and not allow_cannot_measure:
            return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent), help="kit tree to check")
    ap.add_argument("--only", help="comma-separated checks: " + ", ".join(CHECKS))
    ap.add_argument("--json", action="store_true", help="print results as JSON")
    ap.add_argument("--allow-cannot-measure", action="store_true", help="do not fail on CANNOT-MEASURE")
    ap.add_argument("--quiet", action="store_true", help="print status lines only, no details")
    ap.add_argument("--scrub-extra", action="append", default=[], metavar="PATH",
                    help=f"private hashed term list to add to the scrub (also ${SCRUB_EXTRA_ENV})")
    args = ap.parse_args(argv)
    SCRUB_EXTRA[:] = args.scrub_extra
    only = None
    if args.only:
        only = [o.strip() for o in args.only.split(",") if o.strip()]
        unknown = [o for o in only if o not in CHECKS]
        if unknown:
            ap.error("unknown check(s): " + ", ".join(unknown))
    root = Path(args.root)
    if not root.is_dir():
        print(f"CANNOT-MEASURE  root {root} is not a directory")
        return 1
    results = run_checks(root, only)
    code = exit_code(results, args.allow_cannot_measure)
    if args.json:
        print(json.dumps([r.__dict__ for r in results], indent=2))
        return code
    for r in results:
        print(f"{r.status:<15} {r.name:<13} {r.reason}")
        if not args.quiet:
            for d in r.details:
                print(f"{'':<15}   {d}")
    summary = {s: sum(1 for r in results if r.status == s) for s in (CLEAR, BREACH, CANNOT, SKIPPED, INFO)}
    print(f"\nkit_check: {summary[CLEAR]} clear, {summary[BREACH]} breach, {summary[CANNOT]} cannot-measure, "
          f"{summary[SKIPPED]} skipped, {summary[INFO]} info; exit {code}")
    return code


if __name__ == "__main__":
    sys.exit(main())
