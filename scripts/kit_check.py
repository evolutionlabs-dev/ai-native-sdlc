#!/usr/bin/env python3
"""kit_check.py: the kit's own gates, run on the kit itself.

The kit says a gate has three states and that a gate that cannot fail is
worse than none. This script holds the kit to that. Each check prints one
of:

    CLEAR           the check looked and found nothing wrong
    BREACH          the check looked and found a defect (listed)
    CANNOT-MEASURE  the check could not look (an input is missing)

CANNOT-MEASURE is never CLEAR. The exit code is non-zero on any BREACH or
CANNOT-MEASURE; `--allow-cannot-measure` relaxes only the latter. The
em-dash count is informational (INFO) and never changes the exit code.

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
INFO = "INFO"

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".venv", "venv", "node_modules", ".ruff_cache"}
BINARY_SUFFIXES = {".zip", ".pdf", ".png", ".jpg", ".jpeg", ".gif", ".ico", ".pyc", ".whl", ".gz", ".tar"}

ROUTINES = ["lane", "morning", "end-of-day", "manager-pre-push-review", "ship-and-verify", "coordinator", "succession"]
LAYER_ALLOW = {"how to read this file", "read this first", "closing note"}
LAYER_VALUES = ("invariant", "contract", "binding", "capability")
PLACEHOLDER_ALLOW = {"PLACEHOLDER"}  # the generic name the docs use to talk about placeholders
SCRUB_FILE = "scripts/scrub_terms.sha256"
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
PLACEHOLDER_RE = re.compile(r"\{\{([A-Z][A-Z0-9_]*)\}\}")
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
    if not dist.is_dir():
        missing.append("dist/ folder")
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
                problems.append(f"dist/{n} carries another version; the XO must git rm it")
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
    return Result(name, CLEAR, f"VERSION, README, CHANGELOG and dist agree on {version}")


# ---------------------------------------------------------------- 2 layers

def check_layers(root: Path) -> Result:
    name = "layers"
    path = root / "templates" / "AGENTS.md"
    if not path.is_file():
        return Result(name, CANNOT, "templates/AGENTS.md is missing")
    lines = path.read_text(encoding="utf-8").splitlines()
    layer_re = re.compile(r"^\*\*Layer:\*\*\s*(%s)\b" % "|".join(LAYER_VALUES), re.I)
    rules = 0
    problems = []
    fenced = False
    for i, line in enumerate(lines):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        if fenced or not line.startswith("## "):
            continue
        heading = line[3:].strip()
        if heading.lower().rstrip(".:") in LAYER_ALLOW:
            continue
        rules += 1
        window = lines[i + 1:i + 5]
        if not any(layer_re.match(w.strip()) for w in window):
            bad = [w.strip() for w in window if w.strip().lower().startswith("**layer:**")]
            why = f"has a Layer line with an unknown value: {bad[0]!r}" if bad else "has no **Layer:** line within 4 lines"
            problems.append(f"templates/AGENTS.md:{i + 1} '## {heading}' {why}")
    if rules == 0:
        return Result(name, CANNOT, "templates/AGENTS.md has no rule headings to check")
    if problems:
        return Result(name, BREACH, f"{len(problems)} of {rules} rules lack a valid layer", problems)
    return Result(name, CLEAR, f"all {rules} rules carry a layer")


# ---------------------------------------------------------------- 3 placeholders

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
    guide_text = guide.read_text(encoding="utf-8")
    problems = []
    for ph in sorted(used):
        if ph in PLACEHOLDER_ALLOW:
            continue
        if not re.search(r"(?<![A-Z0-9_])%s(?![A-Z0-9_])" % re.escape(ph), guide_text):
            problems.append(f"{{{{{ph}}}}} (first used at {used[ph]}) is not documented in docs/getting-started.md")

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
    return Result(name, CLEAR, f"{len(used)} placeholder(s) documented; none stray outside templates/ and docs/")


# ---------------------------------------------------------------- 4 links

LINK_RE = re.compile(r"!?\[[^\]\n]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
REF_RE = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*<?(\S+?)>?(?:\s+.*)?$")
EXTERNAL_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


def check_links(root: Path) -> Result:
    name = "links"
    md = [(p, t) for p, t in text_files(root) if p.suffix.lower() == ".md"]
    if not md:
        return Result(name, CANNOT, "no markdown files to check")
    templates = root / "templates"
    broken, external = [], []
    checked = 0
    for p, t in md:
        r = rel(root, p)
        body = strip_code(t)
        for lineno, line in enumerate(body.splitlines(), 1):
            targets = [m.group(1) for m in LINK_RE.finditer(line)]
            m = REF_RE.match(line)
            if m:
                targets.append(m.group(1))
            for target in targets:
                if EXTERNAL_RE.match(target):
                    external.append(f"{r}:{lineno} {target}")
                    continue
                path_part = target.split("#", 1)[0].split("?", 1)[0]
                if not path_part or "{{" in target:
                    continue  # same-page anchor, or a link the adopter fills in
                checked += 1
                candidates = [(p.parent / path_part)]
                if path_part.startswith("/"):
                    candidates = [root / path_part.lstrip("/")]
                elif r.startswith("templates/"):
                    # Template files land at the adopter's repo root, so a
                    # link may be relative to templates/ as an install root.
                    candidates.append(templates / path_part)
                if not any(c.exists() for c in candidates):
                    broken.append(f"{r}:{lineno} -> {target}")
    details = broken + [f"external (listed, not fetched): {e}" for e in external]
    if broken:
        return Result(name, BREACH, f"{len(broken)} broken relative link(s) of {checked}; {len(external)} external listed", details)
    return Result(name, CLEAR, f"{checked} relative link(s) resolve; {len(external)} external listed, not fetched", details)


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
    r"\b(%s|\d{1,2})\b(?:[\s-]+[A-Za-z-]+){0,3}?[\s-]+(?:routines|rituals)\b" % "|".join(NUMBER_WORDS),
    re.I,
)


def routine_counts(text: str) -> list[int]:
    flat = re.sub(r"\s+", " ", strip_code(text))
    out = []
    for m in COUNT_RE.finditer(flat):
        w = m.group(1).lower()
        out.append(int(w) if w.isdigit() else NUMBER_WORDS[w])
    return out


def check_routines(root: Path) -> Result:
    name = "routines"
    cmd_dir = root / "templates" / ".claude" / "commands"
    if not cmd_dir.is_dir():
        return Result(name, CANNOT, "templates/.claude/commands/ is missing")
    present = sorted(p.stem for p in cmd_dir.glob("*.md"))
    problems = []
    for r in ROUTINES:
        if r not in present:
            problems.append(f"templates/.claude/commands/{r}.md is missing")
    for s in present:
        if s not in ROUTINES:
            problems.append(f"templates/.claude/commands/{s}.md is not one of the {len(ROUTINES)} routines")
    missing = []
    for doc in ("README.md", "docs/getting-started.md"):
        path = root / doc
        if not path.is_file():
            missing.append(f"{doc} is missing")
            continue
        counts = routine_counts(path.read_text(encoding="utf-8"))
        if not counts:
            missing.append(f"{doc} names no routine count")
        for c in counts:
            if c != len(ROUTINES):
                problems.append(f"{doc} names {c} routines; the kit has {len(ROUTINES)}")
    if problems:
        return Result(name, BREACH, f"{len(problems)} routine problem(s)", problems + missing)
    if missing:
        return Result(name, CANNOT, "could not read the routine count everywhere", missing)
    return Result(name, CLEAR, f"all {len(ROUTINES)} routine files exist; README and getting-started say {len(ROUTINES)}")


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


# ---------------------------------------------------------------- driver

CHECKS = {
    "version": check_version,
    "layers": check_layers,
    "placeholders": check_placeholders,
    "links": check_links,
    "vocabulary": check_vocabulary,
    "em-dash": check_emdash,
    "routines": check_routines,
    "scrub": check_scrub,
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
    summary = {s: sum(1 for r in results if r.status == s) for s in (CLEAR, BREACH, CANNOT, INFO)}
    print(f"\nkit_check: {summary[CLEAR]} clear, {summary[BREACH]} breach, {summary[CANNOT]} cannot-measure, "
          f"{summary[INFO]} info; exit {code}")
    return code


if __name__ == "__main__":
    sys.exit(main())
