#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""install.py: copy the kit's core brief, routines and guides into a repository.

    ./install.sh --demo                             # see it work first, in a throwaway repo
    ./install.sh <target-repo> --hook --commit      # the usual first install
    ./install.sh <target-repo>                      # the core: idempotent
    ./install.sh <target-repo> --with done,fleet    # add modules
    ./install.sh <target-repo> --all                # add every module
    ./install.sh --list-modules                     # what each module adds
    ./install.sh <target-repo> --hook               # write a pre-push hook
    ./install.sh <target-repo> --ci                 # write the pull-request gate
    ./install.sh <target-repo> --set NAME=VALUE     # fill a placeholder yourself
    ./install.sh <target-repo> --check              # write nothing; fail while placeholders remain
    ./install.sh <target-repo> --codeowners @you    # write nothing; print CODEOWNERS lines
    ./install.sh <target-repo> --commands-dir <dir> # routines where another tool looks
    ./install.sh <target-repo> --force              # overwrite files that differ

What it copies, found by glob so new files need no code change:
  templates/*.md                   -> <target>/  (AGENTS.md, CLAUDE.md)
  templates/.claude/commands/*.md  -> <target>/<commands-dir>/
                                      (default .claude/commands, where Claude
                                      Code looks; pass --commands-dir for the
                                      folder another tool reads prompts from)
  docs/*.md                        -> <target>/docs/ai-native-sdlc/
                                      (the guides the installed files cite)
  with --with NAME or --all:
  templates/modules/NAME/brief.md  -> <target>/docs/ai-native-sdlc/modules/NAME.md
  templates/modules/NAME/commands/*.md -> <target>/<commands-dir>/
  and on every core install:
  (a starter)                      -> <target>/.sdlc/stop-paths  (only when
                                      absent; never overwritten, even with
                                      --force: the stop paths are yours; on
                                      by default: AGENTS.md, CLAUDE.md,
                                      .claude/commands/*, .github/workflows/*,
                                      *migrations/*, .env*)
  sdlc/digest.py                   -> <target>/.sdlc/digest.py  (run it as
                                      `python3 .sdlc/digest.py [--since REF]`
                                      from the target's root; stdlib only)
  templates/standing-orders.md     -> <target>/<STANDING_ORDERS_PATH>  (a
                                      stub, only when the installer fills
                                      that slot now and the file is absent;
                                      never overwritten, even with --force)

.sdlc/digest.py carries a stamp line with the sha256 of the kit's file. A
copy that still matches its stamp is the kit's, and a newer kit updates it;
an edited copy is yours, kept and reported, unless --force is given.

Modules block: AGENTS.md holds a block between <!-- sdlc:modules:begin -->
and <!-- sdlc:modules:end -->. The installer rewrites only the text between
those two lines, listing every module installed in the target, its file, and
when to read it. If the lines are missing, it prints the block to paste and
edits nothing.

Inference: it reads the target (through sdlc/infer.py beside this file) and
fills PROJECT_NAME, DEFAULT_BRANCH and TEST_CMD, but only when the value is
found with confidence, and only in files it is writing now. Inference never
edits an existing file. Each value is printed with its source.
STANDING_ORDERS_PATH is the value already in the target's AGENTS.md, else
docs/standing-orders.md (source "default"). When nothing better is found,
defaults fill the rest, so a default install leaves no blank: PROJECT_NAME
is the target directory's name, BRANCH_PREFIX is "agent", and
BRAKE_LOCATION is "a BRAKE file at the repository root; any maintainer".
Each prints as "default" with its source; change it with --set. TEST_CMD
never gets a default. --no-infer turns inference and defaults off.
--set NAME=VALUE (repeatable) fills any placeholder with your value, ahead of
inference and with --no-infer too; --set TEST_CMD=... also names the hook's
test command. Unlike inference, --set also fills a placeholder still unfilled
in a file already there (the core files and the installed modules), without
--force: it replaces only the literal {{NAME}} token, touches no other text,
and reports "filled NAME in <file>".

Hook: --hook writes a pre-push hook (POSIX sh, mode 0755). The hook needs
no kit and no pip. Cheapest check first:
  1. The default branch. A push that deletes it, or is not a fast-forward
     of it (a history rewrite), is blocked as "needs you" unless
     SDLC_APPROVED names someone other than the author of the commit pushed
     (any name, for a deletion). No commit carries a deletion or a rewrite,
     so no trailer approves it. When the remote's branch is a commit the
     clone does not have, it is cannot-measure ("fetch first"). Other
     branches stay free.
  2. Stop classes. Each commit the push sends (remote..local, or every commit
     on no remote ref for a new branch) that carries a Stop-Class: trailer,
     touches a glob in .sdlc/stop-paths (in any case), or changes one of
     the gate's own files (.sdlc/stop-paths, .sdlc/digest.py,
     .sdlc/pr_gate.py, .github/workflows/sdlc-gate.yml: a "gate change",
     always) needs a person: an Approved-by:
     trailer, or SDLC_APPROVED=<name> set for that one push, naming someone
     other than the commit's author. An approval by the commit's own author
     (name or email, any case) does not count ("approved by its own
     author"). Otherwise the push is blocked as "needs you", naming each
     commit and why. The globs are the union of the working copy's file and
     the one on the default branch of the remote being pushed to
     (refs/remotes/<remote>/HEAD, else the DEFAULT_BRANCH recorded in the
     hook at install time, else main or master), so a branch cannot empty
     the list that judges it.
  3. The test command, on the tip only, on a quiet tree. It blocks when the
     tests fail (breach) and when the command cannot run, the tree is not
     quiet, or the commit pushed is not the one checked out (cannot-measure).
This stops mistakes, not a determined agent (an agent can write another
name or pass --no-verify): back it with --ci, CODEOWNERS and branch
protection.
--hook refuses when a pre-push hook the kit did not write already exists,
and when no test command is known (pass --test-command). A hook the kit wrote
(it carries the kit's marker line, or is byte-identical to an earlier kit
hook) is upgraded, keeping its TEST_CMD unless --test-command is given.

CI: --ci writes the server-side gate for pull requests, the half an agent
cannot skip:
  templates/ci/sdlc-gate.yml       -> <target>/.github/workflows/sdlc-gate.yml
                                      (TEST_CMD filled in; GitHub's own
                                      ${{ ... }} expressions left as they are)
  sdlc/pr_gate.py                  -> <target>/.sdlc/pr_gate.py (stdlib;
                                      it classifies with .sdlc/digest.py)
  plus .sdlc/stop-paths (when absent) and .sdlc/digest.py.
The workflow runs on every pull request and every review, with two jobs:
'tests' runs TEST_CMD; 'stop-classes' runs pr_gate.py, which classifies the
pull request's commits as the hook does and passes a stop class only once a
person who wrote none of those commits approves the pull request. Both
files carry a copy stamp: an unedited kit copy is updated (the workflow
keeps its test command unless one is given now); an edited one is kept
unless --force. With no test command known, the workflow is refused. Make
both jobs required checks in branch protection. --ci works on an adopted
repository too, and with --hook.

Commit: --commit makes the install commit itself, after the files (and the
hook, with --hook) are written, so the first push is not blocked. It stages
only the files this run wrote, updated or filled, and the kit's own files
it found unchanged; never a file you changed, and never git add -A. Work
you had staged stays staged and out of the commit. The commit's author and
committer are "ai-native-sdlc installer <installer@localhost>", and it
carries "Approved-by: NAME", NAME from --approver, else the repository's
git config user.name. The hook counts an approval only from someone other
than the commit's author, so this one passes. --commit refuses, writing
nothing, when the target is not in a git work tree, when no name is
known, or when the name is the installer's own. With nothing new to
commit it says so and exits 0. Without --commit, commit the files yourself
and approve the commit under another name (see the guide).

Demo: --demo builds a throwaway repository in a new temporary directory
(never yours; a target, if given, is ignored), installs the kit and the
hook there, and plays five steps: an agent pushes a failing test (blocked),
fixes it (through), changes a stop path (blocked), you approve it
(through), and the digest reads the result. It removes the directory
unless --keep. Exit 0 when every step behaved as promised, 1 when one did
not, 2 when git is missing: CI can run it as a self-test.

--codeowners @HANDLE writes nothing. It prints a CODEOWNERS line for each
active glob in .sdlc/stop-paths (billing/* becomes /billing/), for the
server-side half: code-owner review plus branch protection.

It reads only the folders beside this file and makes no network call.
Re-running with no changes writes nothing and says so. A file that differs
from the kit's (you customised it) is left alone and reported, unless --force
is given. It never deletes.

After installing, it lists every distinct {{PLACEHOLDER}} still unfilled in
the installed files, with a pointer to the table that explains each one in
docs/ai-native-sdlc/getting-started.md.

--check writes nothing. It reads the installed files, modules included, and
exits 0 when no placeholder is left and the modules block is current (clear),
1 otherwise (breach), and 2 when the target has no installed AGENTS.md to
read (cannot-measure). Put it in CI.

A repository already adopted with adopt.py (it has .sdlc/edition.json) gets
no brief and no routines, because both paths write AGENTS.md; pass --force
to switch paths on purpose. --hook and --ci still work there: they write
the hook or the CI gate, plus .sdlc/stop-paths (when absent) and
.sdlc/digest.py, and nothing else.

Exit: 0 installed (or nothing to do); 1 the target is not a directory,
--commands-dir leaves the target, a module name is unknown, the target was
adopted with adopt.py and neither --hook nor --ci was given, or the hook,
the workflow or the commit was refused; 2 the kit is incomplete (no
templates/ or no docs/, or no templates/ci/ for --ci).

This is the prose path. For the tool path (infer the repo, render a one-page
AGENTS.md from rules as data, and grade it with the doctor), see adopt.py and
sdlc/README.md. Both write AGENTS.md, so pick one owner for that file.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE / "templates"
DOCS = HERE / "docs"
DEFAULT_COMMANDS_DIR = ".claude/commands"
DOCS_DEST = "docs/ai-native-sdlc"
MODULES_DEST = DOCS_DEST + "/modules"
GUIDE = DOCS_DEST + "/getting-started.md"
SKIP_NAMES = {"README.md"}  # notes about the templates, not templates
# The standing-orders stub is copied to wherever STANDING_ORDERS_PATH points,
# not to the target's root, so the core glob skips it.
ORDERS_STUB = "standing-orders.md"
ORDERS_PH = "STANDING_ORDERS_PATH"
# Routines the kit renamed. Old copies in a target are reported, never deleted.
RENAMED = {"sub-qb.md": "coordinator.md"}  # kit-check: allow-retired-term
# A kit placeholder: {{NAME}}. Never ${{ ... }}, which is a GitHub Actions
# expression in the CI workflow and is left exactly as written.
PLACEHOLDER_RE = re.compile(r"(?<!\$)\{\{([A-Z][A-Z0-9_]*)\}\}")
BEGIN = "<!-- sdlc:modules:begin -->"
END = "<!-- sdlc:modules:end -->"
BLOCK_RE = re.compile(re.escape(BEGIN) + r".*?" + re.escape(END), re.S)
# Placeholder -> the sdlc.infer key that can fill it.
INFERABLE = {"PROJECT_NAME": "project_name", "DEFAULT_BRANCH": "default_branch", "TEST_CMD": "test_command"}
TEMPLATE_KINDS = ("template", "module")
STOP_PATHS_REL = ".sdlc/stop-paths"
DIGEST_REL = ".sdlc/digest.py"
KIT_DIGEST = HERE / "sdlc" / "digest.py"
PR_GATE_REL = ".sdlc/pr_gate.py"
KIT_PR_GATE = HERE / "sdlc" / "pr_gate.py"
WORKFLOW_REL = ".github/workflows/sdlc-gate.yml"
CI_TEMPLATE = TEMPLATES / "ci" / "sdlc-gate.yml"
CI_NEXT_STEP = "In branch protection, require the checks 'tests' and 'stop-classes'"
# The second line of an installed digest.py: the sha256 of the kit's file.
# While the rest of the file still hashes to it, the copy is the kit's, and
# a newer kit updates it; once edited, it is yours and is kept.
COPY_STAMP = "# ai-native-sdlc-kit copy sha256={}: install.sh updates this file while it is unchanged."
COPY_STAMP_RE = re.compile(r"^# ai-native-sdlc-kit copy sha256=([0-9a-f]{64}):.*\n", re.M)
STOP_PATHS_STARTER = """\
# Stop paths: a change under one of these paths needs a person.
#
# One glob per line; a line starting with # is a comment. A glob matches
# the path from the repository root, and * also matches /, so billing/*
# covers billing/x/y.py. A trailing / means the whole folder.
#
# Three tools read this file:
#   - the pre-push hook (install.sh --hook) blocks a push that sends a
#     commit touching one of these paths with no Approved-by: trailer;
#   - the pull-request gate (install.sh --ci) fails such a pull request
#     until someone who wrote none of its commits approves it;
#   - the digest (python3 .sdlc/digest.py) lists such commits under
#     "Needs you".
# For the server's side, `install.sh <repo> --codeowners @you` prints a
# CODEOWNERS line for each glob. Commit this file.
#
# On by default: the brief and routines (the human's), CI, schema changes
# and secrets. Harmless when a path is absent; delete any you do not want.
AGENTS.md
CLAUDE.md
.claude/commands/*
.github/workflows/*
*migrations/*
.env*
#
# More examples: uncomment the lines that apply, or add your own.
# billing/*
# docs/public/*
"""


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------- the kit

def template_files(templates: Path = TEMPLATES) -> list[Path]:
    """Every core template, sorted. [] when templates/ is absent."""
    if not templates.is_dir():
        return []
    out = sorted(p for p in templates.glob("*.md")
                 if p.is_file() and p.name not in SKIP_NAMES and p.name != ORDERS_STUB)
    commands = templates / ".claude" / "commands"
    if commands.is_dir():
        out.extend(sorted(p for p in commands.glob("*.md") if p.is_file()))
    return out


def doc_files(docs: Path = DOCS) -> list[Path]:
    """Every guide to copy, sorted. [] when docs/ is absent."""
    if not docs.is_dir():
        return []
    return sorted(p for p in docs.glob("*.md") if p.is_file())


def brief_line(text: str, label: str) -> str:
    """The text after '**<label>:**' to the end of its paragraph (wrapped
    lines joined by one space), or ''."""
    m = re.search(r"^\*\*%s:\*\*[ \t]*(.*(?:\n(?![ \t]*\n)(?!#)(?!\*\*).*)*)" % re.escape(label), text, re.M)
    return " ".join(m.group(1).split()) if m else ""


def modules(templates: Path = TEMPLATES) -> dict[str, dict]:
    """name -> {'brief', 'routines', 'adds', 'need'} for every module the kit ships."""
    root = templates / "modules"
    out: dict[str, dict] = {}
    if not root.is_dir():
        return out
    for d in sorted(p for p in root.iterdir() if p.is_dir()):
        brief = d / "brief.md"
        if not brief.is_file():
            continue
        try:
            text = brief.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            text = ""
        cmds = d / "commands"
        routines = sorted(p for p in cmds.glob("*.md") if p.is_file()) if cmds.is_dir() else []
        out[d.name] = {"brief": brief, "routines": routines,
                       "adds": brief_line(text, "Adds"), "need": brief_line(text, "You need it when")}
    return out


def _commands_dir(value: str) -> str | None:
    """A relative POSIX path inside the target, or None when it would leave it."""
    p = PurePosixPath(value.replace("\\", "/"))
    if p.is_absolute() or ".." in p.parts or re.match(r"^[A-Za-z]:", value):
        return None
    s = str(p)
    return "" if s == "." else s


def _in_commands(cdir: str, name: str) -> str:
    return str(PurePosixPath(cdir) / name) if cdir else name


def plan(templates: Path, docs: Path, commands_dir: str, with_modules: tuple = ()) -> list[tuple[Path, str, str]]:
    """(source, destination relative to the target, kind) for every file.

    kind is 'template' (core), 'module' (a module brief or routine) or 'guide'.
    """
    out = []
    commands = templates / ".claude" / "commands"
    for src in template_files(templates):
        if src.parent == commands:
            dest = _in_commands(commands_dir, src.name)
        else:
            dest = src.relative_to(templates).as_posix()
        out.append((src, dest, "template"))
    known = modules(templates)
    for name in with_modules:
        m = known[name]
        out.append((m["brief"], f"{MODULES_DEST}/{name}.md", "module"))
        for src in m["routines"]:
            out.append((src, _in_commands(commands_dir, src.name), "module"))
    for src in doc_files(docs):
        out.append((src, f"{DOCS_DEST}/{src.name}", "guide"))
    return out


# ---------------------------------------------------------------- inference

def _load_infer():
    """The kit's own sdlc.infer, or None when sdlc/ is not beside this file."""
    if not (HERE / "sdlc" / "infer.py").is_file():
        return None
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    try:
        from sdlc import infer as mod
    except Exception:  # a broken copy of the kit: say so, install anyway
        return None
    return mod


def _confident(key: str, value) -> str:
    """'' when a found value is confident enough to write, else why not."""
    src = value.source or ""
    if key == "project_name" and src == "from the directory name":
        return f"only the directory name ({value.value}) was found"
    if key == "default_branch" and "no commits yet" in src:
        return f"the repository has no commits yet, so {value.value} is a guess"
    if key == "test_command" and "also found" in src:
        return f"more than one test runner ({src}), so the choice is yours"
    return ""


def infer_values(target: Path, enabled: bool = True, test_command: str | None = None,
                 sets: dict[str, str] | None = None):
    """(values to fill, report rows (placeholder, value or None, source or reason), note).

    sets (from --set NAME=VALUE) wins over inference and applies with it off.
    """
    sets = dict(sets or {})
    values: dict[str, str] = {}
    rows: list[tuple[str, str | None, str]] = []
    note = ""
    found = {}
    mod = None
    if enabled:
        mod = _load_infer()
        if mod is None:
            note = "inference unavailable: sdlc/infer.py is not beside install.py"
        else:
            try:
                found = mod.infer(target)
            except Exception as exc:  # inference never blocks an install
                note = f"inference failed ({type(exc).__name__}: {exc})"
            finder = getattr(mod, "infer_standing_orders_path", None)
            if finder is not None:
                try:
                    found["standing_orders_path"] = finder(target)
                except Exception:  # never blocks an install; the slot stays a blank
                    pass
    for ph, key in list(INFERABLE.items()) + [(ORDERS_PH, "standing_orders_path")]:
        if ph in sets:
            continue  # reported below, from --set
        if ph == "TEST_CMD" and test_command:
            values[ph] = test_command
            rows.append((ph, test_command, "from --test-command"))
            continue
        if not enabled or key not in found:
            continue
        v = found[key]
        if not v.is_set:
            rows.append((ph, None, v.reason))
            continue
        why = _confident(key, v)
        if why:
            rows.append((ph, None, why + "; fill it yourself"))
            continue
        values[ph] = v.value  # infer already chose python or python3 by PATH
        rows.append((ph, v.value, v.source))
    if enabled:
        _fill_defaults(target, values, rows, sets)
    for ph, value in sets.items():
        values[ph] = value
        rows.append((ph, value, "from --set"))
    return values, rows, note


# The value a slot gets when nothing better is found, so a default install
# leaves no blank. Each is printed as "default" with its source; --set
# changes it, and --no-infer turns defaults off with inference.
DEFAULTS = {
    "BRANCH_PREFIX": ("agent", "default: the kit's example"),
    "BRAKE_LOCATION": ("a BRAKE file at the repository root; any maintainer", "default: the kit's example"),
}


def _fill_defaults(target: Path, values: dict, rows: list, sets: dict) -> None:
    """Fill PROJECT_NAME (the directory's name), BRANCH_PREFIX and
    BRAKE_LOCATION when neither --set nor inference gave them, replacing the
    "not filled" row each had."""
    name = Path(target).resolve().name
    wanted = {"PROJECT_NAME": (name, "default: the directory name"), **DEFAULTS}
    for ph, (value, src) in wanted.items():
        if ph in sets or ph in values or not value:
            continue
        values[ph] = value
        row = (ph, value, src + "; change it with --set")
        at = next((i for i, r in enumerate(rows) if r[0] == ph), None)
        if at is None:
            rows.append(row)
        else:
            rows[at] = row  # in place of its "not filled" row


def fill(text: str, values: dict[str, str]) -> str:
    """Put each value in place of its {{NAME}}. Only kit placeholders: a GitHub
    expression (${{ ... }}) is never touched."""
    return PLACEHOLDER_RE.sub(lambda m: values.get(m.group(1), m.group(0)), text)


def fill_existing(path: Path, sets: dict[str, str]) -> list[str]:
    """Fill the --set placeholders still unfilled in a file already there.
    Only the literal {{NAME}} tokens change, in one pass (a value that holds
    another token is not filled again); every other byte, line endings
    included, stays. Returns the names filled, [] when none (nothing written)."""
    if not sets or path.is_symlink() or not path.is_file():
        return []
    try:
        text = path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    names = sorted(set(PLACEHOLDER_RE.findall(text)) & set(sets))
    if names:
        _write(path, fill(text, {n: sets[n] for n in names}))
    return names


# ---------------------------------------------------------------- modules block

def installed_modules(target: Path) -> list[str]:
    d = target / MODULES_DEST
    if not d.is_dir():
        return []
    return sorted(p.stem for p in d.glob("*.md") if p.is_file())


def block_body(target: Path, templates: Path = TEMPLATES) -> str:
    """The text that belongs between the markers in the target's AGENTS.md."""
    names = installed_modules(target)
    if not names:
        return ("No modules are installed. To add one, run this from the kit:\n"
                "`./install.sh <this repo> --with <name>`.\n"
                "`./install.sh --list-modules` lists them.")
    known = modules(templates)
    lines = [_wrap("Installed modules. Read a module's file when its line applies to your task:"), ""]
    for name in names:
        try:
            text = (target / MODULES_DEST / f"{name}.md").read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            text = ""
        need = brief_line(text, "You need it when") or "(its file states no 'You need it when' line)"
        line = f"- **{name}**: `{MODULES_DEST}/{name}.md`. You need it when: {need}"
        routines = [p.stem for p in known.get(name, {}).get("routines", [])]
        if routines:
            line += " Routines: " + ", ".join(routines) + "."
        lines.append(_wrap(line, indent="  "))
    return "\n".join(lines)


def _wrap(text: str, indent: str = "") -> str:
    """Wrap to the kit's 78 columns; never split a path or a word."""
    return textwrap.fill(text, 78, subsequent_indent=indent, break_long_words=False, break_on_hyphens=False)


def block_text(target: Path, templates: Path = TEMPLATES) -> str:
    return f"{BEGIN}\n{block_body(target, templates)}\n{END}"


def _blank_block(text: str) -> str:
    return BLOCK_RE.sub(BEGIN + END, text, count=1)


def current_block(text: str) -> str | None:
    """The block as it stands, or None when the markers are missing or out of order."""
    m = BLOCK_RE.search(text)
    return m.group(0) if m else None


def update_block(target: Path, templates: Path = TEMPLATES) -> str:
    """'updated', 'unchanged', 'no-markers' or 'no-agents'. Touches only the block."""
    path = target / "AGENTS.md"
    if not path.is_file():
        return "no-agents"
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return "no-markers"
    old = current_block(text)
    if old is None:
        return "no-markers"
    new = block_text(target, templates)
    if old == new:
        return "unchanged"
    _write(path, text.replace(old, new, 1))
    return "updated"


# ---------------------------------------------------------------- install

def _write(dest: Path, text: str) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".sdlc-tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    tmp.replace(dest)  # whole file or nothing


def _same(dest: Path, candidates: list[str]) -> bool:
    try:
        have = _blank_block(dest.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return False
    return any(have == _blank_block(c) for c in candidates)


def unfilled(target: Path, rels: list[str]) -> dict[str, list[str]]:
    """Placeholder name -> installed files that still hold it."""
    found: dict[str, list[str]] = {}
    for rel in rels:
        p = target / rel
        try:
            text = p.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for name in sorted(set(PLACEHOLDER_RE.findall(text))):
            found.setdefault(name, []).append(rel)
    return dict(sorted(found.items()))


def installed_template_rels(target: Path, templates: Path, docs: Path, cdir: str) -> list[str]:
    """Core templates and installed modules (briefs and their routines) present in the target."""
    rels = [rel for _, rel, kind in plan(templates, docs, cdir) if kind == "template"]
    known = modules(templates)
    for name in installed_modules(target):
        rels.append(f"{MODULES_DEST}/{name}.md")
        rels += [_in_commands(cdir, p.name) for p in known.get(name, {}).get("routines", [])]
    seen, out = set(), []
    for r in rels:
        if r not in seen and (target / r).is_file():
            seen.add(r)
            out.append(r)
    return out


def _install_stop_paths(target: Path, result: dict) -> None:
    """Write the starter .sdlc/stop-paths when absent. Never overwrites, even with --force."""
    dest = target / STOP_PATHS_REL
    if dest.exists():
        try:
            same = dest.read_text(encoding="utf-8") == STOP_PATHS_STARTER
        except (OSError, UnicodeDecodeError):
            same = False
        result["unchanged" if same else "yours"].append(STOP_PATHS_REL)
        return
    _write(dest, STOP_PATHS_STARTER)
    result["written"].append(STOP_PATHS_REL)


def _orders_rel(value: str | None) -> str | None:
    """STANDING_ORDERS_PATH as a file path inside the target, or None (a URL,
    an absolute path, one that leaves the target, or not a path at all)."""
    if not value:
        return None
    v = value.strip().strip("`").strip()
    if (not v or "://" in v or re.search(r"\s", v) or v.endswith(("/", "\\"))
            or "{{" in v or re.match(r"^[A-Za-z]:", v)):
        return None
    p = PurePosixPath(v.replace("\\", "/"))
    if p.is_absolute() or ".." in p.parts or str(p) in ("", "."):
        return None
    return str(p)


def _install_orders_stub(target: Path, value: str | None, filled: bool, result: dict,
                         templates: Path = TEMPLATES) -> None:
    """The standing-orders stub at STANDING_ORDERS_PATH: written only when a
    file written now got that slot filled and nothing is there yet; a file
    that is there is reported unchanged and never touched, even with --force."""
    rel = _orders_rel(value)
    if rel is None:
        if filled:
            result["notes"].append(f"no standing-orders stub written: {ORDERS_PH} ({value}) is not a file "
                                   "path inside the target")
        return
    if any(rel in result[k] for k in ("written", "unchanged", "kept", "updated", "yours")):
        return  # a file the kit installs anyway (e.g. AGENTS.md): already reported
    dest = target / rel
    if dest.exists() or dest.is_symlink():
        result["unchanged"].append(rel)
        result["orders"] = rel
        return
    if not filled:
        return
    src = templates / ORDERS_STUB
    try:
        text = src.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        result["notes"].append(f"no standing-orders stub written: this kit has no templates/{ORDERS_STUB}")
        return
    _write(dest, text)
    result["written"].append(rel)
    result["orders"] = rel


def stamped_copy(source: bytes) -> bytes:
    """The kit's digest.py as installed: its first line, the copy stamp, then the rest."""
    first, nl, rest = source.partition(b"\n")
    stamp = COPY_STAMP.format(_sha256(source)).encode("utf-8")
    return first + nl + stamp + b"\n" + rest


def untouched_copy(installed: bytes) -> bool:
    """True when an installed copy still hashes to its own stamp (a kit copy nobody edited)."""
    text = installed.decode("utf-8", errors="replace")
    m = COPY_STAMP_RE.search(text)
    if not m:
        return False
    return _sha256((text[:m.start()] + text[m.end():]).encode("utf-8")) == m.group(1)


def _install_stamped(target: Path, result: dict, force: bool, new: bytes, rel: str) -> None:
    """Write a stamped kit file at rel: written when absent, updated when it is
    an unedited older kit copy, kept when edited (unless force)."""
    dest = target / rel
    if dest.exists():
        old = dest.read_bytes() if dest.is_file() else b""
        if old == new:
            result["unchanged"].append(rel)
            return
        if dest.is_file() and untouched_copy(old):
            result["updated"].append(rel)
        elif not force or not dest.is_file():
            result["kept"].append(rel)
            return
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".sdlc-tmp")
    tmp.write_bytes(new)
    tmp.replace(dest)
    if rel not in result["updated"]:
        result["written"].append(rel)


def _install_digest(target: Path, result: dict, force: bool, kit_digest: Path,
                    rel: str = DIGEST_REL) -> None:
    """Copy a kit script (digest.py, pr_gate.py) to rel, stamped."""
    if not kit_digest.is_file():
        result["notes"].append(f"{rel} not installed: this kit has no sdlc/{kit_digest.name}")
        return
    _install_stamped(target, result, force, stamped_copy(kit_digest.read_bytes()), rel)


def adopted(target: Path) -> bool:
    """True when adopt.py owns this repository's AGENTS.md (.sdlc/edition.json exists)."""
    return (Path(target) / ".sdlc" / "edition.json").exists()


def install_gate_files(target: Path, result: dict | None = None, force: bool = False,
                       kit_digest: Path = KIT_DIGEST) -> dict:
    """The files the hook and the digest read, and nothing else: the starter
    .sdlc/stop-paths (only when absent) and .sdlc/digest.py. Neither writes
    AGENTS.md, so this runs on an adopted repository too."""
    if result is None:
        result = {"written": [], "unchanged": [], "kept": [], "updated": [], "yours": [], "notes": []}
    _install_stop_paths(Path(target), result)
    _install_digest(Path(target), result, force, kit_digest)
    return result


RUN_TEST_RE = re.compile(r"^      TEST_CMD: \|-\n {8}(.*)$", re.M)


def workflow_test_command(text: str) -> str | None:
    """The test command in an installed workflow (the line under 'TEST_CMD: |-'), or None."""
    m = RUN_TEST_RE.search(text)
    v = m.group(1).strip() if m else ""
    return v if v and not PLACEHOLDER_RE.search(v) else None


def stamped_text(text: str) -> bytes:
    """A filled template as installed: its opening # comment lines, then the
    copy stamp (the sha256 of the text without it), then the rest."""
    lines = text.splitlines(keepends=True)
    n = 0
    while n < len(lines) and lines[n].startswith("#"):
        n += 1
    stamp = COPY_STAMP.format(_sha256(text.encode("utf-8"))) + "\n"
    return "".join(lines[:n] + [stamp] + lines[n:]).encode("utf-8")


def install_ci(target: Path, test_command: str | None, result: dict | None = None, force: bool = False,
               ci_template: Path = CI_TEMPLATE, kit_digest: Path = KIT_DIGEST,
               kit_pr_gate: Path = KIT_PR_GATE, gate_files: bool = True) -> tuple[int, str, dict]:
    """The server-side gate: .github/workflows/sdlc-gate.yml (TEST_CMD filled in)
    and .sdlc/pr_gate.py, plus the files they read (.sdlc/stop-paths when
    absent, .sdlc/digest.py). Writes no AGENTS.md, so it runs on an adopted
    repository too. (exit code, message, result).

    A workflow the kit wrote and nobody edited (it still matches its stamp)
    is updated, keeping its test command unless one is given now. An edited
    one is kept unless force. With no test command known, the workflow is
    refused: a 'tests' job with nothing to run would pass every pull request.
    """
    target = Path(target)
    if result is None:
        result = {"written": [], "unchanged": [], "kept": [], "updated": [], "yours": [], "notes": []}
    if not target.is_dir():
        return 1, f"ci refused: {target} is not a directory. Nothing was written.", result
    if gate_files:  # the core install and --hook have already written them
        install_gate_files(target, result, force, kit_digest)
    _install_digest(target, result, force, kit_pr_gate, PR_GATE_REL)
    if not ci_template.is_file():
        return 2, f"ci refused: this kit has no templates/ci/{ci_template.name}, so no workflow was written.", result
    dest = target / WORKFLOW_REL
    old = None
    if dest.is_file():
        try:
            old = dest.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            old = None
    cmd = test_command
    if not cmd and old is not None and untouched_copy(old.encode("utf-8")):
        cmd = workflow_test_command(old)
    if not cmd:
        return 1, (f"ci refused: no test command is known, so {WORKFLOW_REL} was not written (a 'tests' job "
                   "with nothing to run would pass every pull request). Pass --test-command 'CMD' or "
                   "--set TEST_CMD='CMD'."), result
    if "\n" in cmd or "\r" in cmd:
        return 1, f"ci refused: the test command must be one line, so {WORKFLOW_REL} was not written.", result
    text = fill(ci_template.read_text(encoding="utf-8"), {"TEST_CMD": cmd})
    left = sorted(set(PLACEHOLDER_RE.findall(text)))
    if left:
        return 2, (f"ci refused: the kit's workflow holds placeholders the installer does not fill "
                   f"({', '.join(left)}), so it was not written."), result
    _install_stamped(target, result, force, stamped_text(text), WORKFLOW_REL)
    if WORKFLOW_REL in result["kept"]:
        return 0, (f"ci: {WORKFLOW_REL} differs from the kit's (you edited it), so it was kept; re-run with "
                   f"--force to replace it. {CI_NEXT_STEP}."), result
    return 0, (f"ci: {WORKFLOW_REL} runs two jobs on every pull request and every review: 'tests' runs "
               f"`{cmd}`, and 'stop-classes' runs {PR_GATE_REL}, which passes a pull request with a commit "
               "in a stop class only once a person who wrote none of those commits approves it.\n"
               f"Next step: {CI_NEXT_STEP}."), result


def install(target: Path, force: bool = False, templates: Path = TEMPLATES, docs: Path = DOCS,
            commands_dir: str = DEFAULT_COMMANDS_DIR, with_modules: tuple = (),
            values: dict | None = None, kit_digest: Path = KIT_DIGEST,
            sets: dict | None = None) -> dict:
    """Copy the core, the named modules and the guides into target, plus the
    starter .sdlc/stop-paths (only when absent), .sdlc/digest.py, and the
    standing-orders stub at STANDING_ORDERS_PATH (only when this run fills
    that slot and the file is absent).

    Returns {'written', 'unchanged', 'kept', 'renamed', 'unfilled', 'block',
    'updated', 'yours', 'notes', 'filled'} (paths relative to the target),
    plus 'note' and 'code' when nothing was installed. `values` fills
    placeholders, only in files written now. `sets` (from --set) also fills
    a placeholder still unfilled in a core or installed module file already
    there, token only; 'filled' lists (name, file) for each.
    """
    values = values or {}
    result = {"written": [], "unchanged": [], "kept": [], "renamed": [], "unfilled": {}, "block": "",
              "updated": [], "yours": [], "notes": [], "filled": []}
    missing = []
    if not template_files(templates):
        missing.append(f"no templates found under {templates}")
    if not doc_files(docs):
        missing.append(f"no guides found under {docs}")
    if missing:
        result.update(note="; ".join(missing) + "; the kit is incomplete, so nothing was installed", code=2)
        return result
    known = modules(templates)
    unknown = [m for m in with_modules if m not in known]
    if unknown:
        result.update(note=f"unknown module(s): {', '.join(unknown)}. This kit has: "
                           f"{', '.join(known) or 'no modules'}. Nothing installed", code=1)
        return result
    target = Path(target)
    if not target.is_dir():
        result.update(note=f"{target} is not a directory; nothing installed", code=1)
        return result
    cdir = _commands_dir(commands_dir)
    if cdir is None:
        result.update(note=f"--commands-dir {commands_dir} must be a relative path inside the target; "
                           "nothing installed", code=1)
        return result
    if adopted(target) and not force:
        result.update(note=f"{target} was adopted with adopt.py (.sdlc/edition.json), and both paths "
                           "write AGENTS.md; pick one owner. Edit .sdlc/overlay.yaml and re-run adopt.py, "
                           "or pass --force to switch to the prose path on purpose. Nothing installed. "
                           f"To add the hook alone: ./install.sh {shlex.quote(str(target))} --hook", code=1)
        return result
    files = plan(templates, docs, cdir, tuple(with_modules))
    orders_filled = False  # did a file written now get STANDING_ORDERS_PATH filled?
    for src, rel, kind in files:
        dest = target / rel
        raw = src.read_text(encoding="utf-8")
        text = fill(raw, values) if kind in TEMPLATE_KINDS else raw
        if dest.exists():
            if dest.is_file() and _same(dest, [text, raw]):
                result["unchanged"].append(rel)
                continue
            if not force or not dest.is_file():
                result["kept"].append(rel)
                continue
        _write(dest, text)
        result["written"].append(rel)
        if kind in TEMPLATE_KINDS and ORDERS_PH in values and "{{" + ORDERS_PH + "}}" in raw:
            orders_filled = True
    for rel in installed_template_rels(target, templates, docs, cdir) if sets else []:
        if rel in result["written"]:
            continue  # filled as it was written
        names = fill_existing(target / rel, sets)
        if names and rel in result["unchanged"]:
            result["unchanged"].remove(rel)  # no longer the kit's text as shipped
        result["filled"] += [(n, rel) for n in names]
        orders_filled = orders_filled or ORDERS_PH in names
    install_gate_files(target, result, force, kit_digest)
    _install_orders_stub(target, values.get(ORDERS_PH), orders_filled, result, templates)
    shipped ={PurePosixPath(rel).name for _, rel, kind in files if kind in TEMPLATE_KINDS}
    for old, new in RENAMED.items():
        old_rel, new_rel = _in_commands(cdir, old), _in_commands(cdir, new)
        if (target / old_rel).exists() and new in shipped:
            result["renamed"].append((old_rel, new_rel))
    result["block"] = update_block(target, templates)
    result["unfilled"] = unfilled(target, installed_template_rels(target, templates, docs, cdir))
    return result


def check(target: Path, templates: Path = TEMPLATES, docs: Path = DOCS,
          commands_dir: str = DEFAULT_COMMANDS_DIR) -> tuple[str, dict[str, list[str]], list[str]]:
    """Read-only: ('clear' | 'breach' | 'cannot-measure', unfilled placeholders, other problems)."""
    target = Path(target)
    cdir = _commands_dir(commands_dir)
    if not (target / "AGENTS.md").is_file() or cdir is None:
        return "cannot-measure", {}, []
    found = unfilled(target, installed_template_rels(target, templates, docs, cdir))
    problems = []
    try:
        block = current_block((target / "AGENTS.md").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        block = None
    if block is not None and block != block_text(target, templates):
        problems.append("the modules block in AGENTS.md does not match the modules installed "
                        f"({', '.join(installed_modules(target)) or 'none'}); re-run the installer")
    return ("breach" if found or problems else "clear"), found, problems


# ---------------------------------------------------------------- hook

HOOK_MARKER = "# ai-native-sdlc-kit: pre-push hook"
# sha256 of each earlier kit hook, with its TEST_CMD= line put back to the
# template's, so an untouched hook from an older kit is upgraded on --hook.
PREVIOUS_HOOKS = {
    "d8166cdb9a33c5f44b2ba4346ef8a069e69293e4c1f100ae9b4c71fda8f62656",  # 3.0 round 3: tests only
}

HOOK = r"""#!/bin/sh
# ai-native-sdlc-kit: pre-push hook
# Written by the AI-Native SDLC Kit (install.sh --hook). While the line
# above is here, install.sh --hook replaces this file with the kit's newest
# hook, keeping TEST_CMD. Delete that line to make the file yours.
#
# It needs no kit and no pip. The brake first: while a file named BRAKE is
# at the repository root, every push is refused (remove the file to lift
# it). Then three checks, cheapest first:
#
# 1. The default branch. A push that deletes it, or that is not a
#    fast-forward of it (a history rewrite, e.g. git push --force), needs a
#    person: SDLC_APPROVED=<name> set for this one push, naming someone who
#    is not the author of the commit pushed (for a deletion, any name). No
#    commit carries a deletion or a rewrite, so no trailer can approve it.
#    When the remote's branch is a commit this clone does not have, the
#    hook cannot tell, and blocks as cannot-measure: fetch first. Other
#    branches stay free: a lane may rebase its own branch.
# 2. Stop classes. A commit this push sends (remote..local, or, for a new
#    branch, every commit on no remote ref) is in a stop class when it
#    carries a Stop-Class: trailer, touches a path matching a glob in
#    .sdlc/stop-paths (in any case: billing/* covers Billing/x.py), or
#    changes one of the gate's own files (a gate change, always):
#    .sdlc/stop-paths, .sdlc/digest.py, .sdlc/pr_gate.py or
#    .github/workflows/sdlc-gate.yml. The globs are the union of the working
#    copy's file and the one on the remote's default branch, so a branch
#    cannot empty the list that judges it. Such a commit needs a person: an
#    Approved-by: trailer whose name is not the commit's author, or
#    SDLC_APPROVED=<name> (not the author) set for this one push. An
#    approval by the commit's own author does not count. Otherwise the push
#    is blocked as "needs you".
#    This stops mistakes, not a determined agent: an agent can write
#    another name, or push with --no-verify. Back it with CODEOWNERS and
#    branch protection on the server (install.sh --ci).
# 3. The core push gate: your test command passes on a quiet tree. It tests
#    the tip only (the checked-out commit), not each commit pushed, and it
#    cannot see a test that was weakened. It blocks on breach (the tests
#    fail) and on cannot-measure (the command cannot run, the tree is not
#    quiet, or the commit pushed is not the one checked out). To change the
#    command, edit TEST_CMD below.
TEST_CMD=@TEST_CMD@
# The remote's default branch, read when the remote has no HEAD ref.
DEFAULT_BRANCH=@DEFAULT_BRANCH@
STOP_PATHS=.sdlc/stop-paths
GATE_FILES=".sdlc/stop-paths, .sdlc/digest.py, .sdlc/pr_gate.py, .github/workflows/sdlc-gate.yml"
GUIDE=docs/ai-native-sdlc/getting-started.md

say() { printf 'pre-push: %s\n' "$*" >&2; }
zero() { case "$1" in *[!0]*) return 1 ;; *) return 0 ;; esac; }
trim() { printf '%s' "$1" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//'; }
lower() { trim "$1" | tr '[:upper:]' '[:lower:]'; }

remote=${1:-}
top=$(git rev-parse --show-toplevel 2>/dev/null) || {
  say "cannot-measure: not inside a git work tree, so nothing was checked. Push blocked."
  exit 1
}
cd "$top" || exit 1

refs=$(cat)

# The brake: while a file named BRAKE is at the repository root, no push goes.
if [ -e BRAKE ]; then
  say "BRAKE is on: a file named BRAKE is at the repository root, so every push is refused. To lift it, remove the file (rm BRAKE). Push blocked."
  exit 1
fi

# trailer SHA KEY: the values of the KEY: trailers on commit SHA, one a line.
trailer() {
  v=$(git log -1 --format="%(trailers:key=$2,valueonly)" "$1" 2>/dev/null) || v='%(trailers'
  case "$v" in
    *'%(trailers'*)  # an old git without trailer keys: read the message
      v=$(git log -1 --format=%B "$1" | grep -i "^$2:" | sed 's/^[^:]*:[[:space:]]*//') ;;
  esac
  printf '%s\n' "$v" | sed '/^[[:space:]]*$/d'
}

# is_author SHA NAME: true when NAME is the author of SHA: the author's
# name or email, trimmed, any case, or a "name <email>" naming either.
is_author() {
  v=$(lower "$2")
  [ -n "$v" ] || return 1
  an=$(lower "$(git log -1 --format=%an "$1")")
  ae=$(lower "$(git log -1 --format=%ae "$1")")
  [ "x$v" = "x$an" ] && return 0
  [ -n "$ae" ] && [ "x$v" = "x$ae" ] && return 0
  case "$v" in
    *'<'*'>'*)
      em=$(lower "$(printf '%s' "$v" | sed -n 's/.*<\([^>]*\)>.*/\1/p')")
      nm=$(lower "${v%%<*}")
      [ -n "$ae" ] && [ "x$em" = "x$ae" ] && return 0
      [ -n "$nm" ] && [ "x$nm" = "x$an" ] && return 0
      ;;
  esac
  return 1
}

# globs FILE-TEXT on stdin: comments and blank lines dropped, a leading /
# dropped, a trailing / read as the whole folder. In a case pattern *
# also matches /, so billing/* covers billing/x/y.py. Matching is in any
# case (see first_glob): on macOS and Windows Billing/ is billing/.
globs_of() {
  sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' -e '/^#/d' -e '/^$/d' \
      -e 's#^/##' -e 's#/$#/*#'
}

# The stop paths: the working copy's file plus the one on the remote's
# default branch (refs/remotes/<remote>/HEAD, else DEFAULT_BRANCH above,
# else main or master), so a branch never rewrites the gate that judges it.
globs=""
from="the working copy"
if [ -f "$STOP_PATHS" ]; then
  globs=$(globs_of < "$STOP_PATHS")
fi
default=""
if [ -n "$remote" ]; then
  default=$(git symbolic-ref -q "refs/remotes/$remote/HEAD" 2>/dev/null) || default=""
  default=${default#"refs/remotes/$remote/"}
  [ -n "$default" ] || default=$DEFAULT_BRANCH
  if [ -z "$default" ]; then
    for b in main master; do
      if git rev-parse -q --verify "refs/remotes/$remote/$b^{commit}" >/dev/null 2>&1; then
        default=$b
        break
      fi
    done
  fi
fi
if [ -n "$default" ] &&
   git rev-parse -q --verify "refs/remotes/$remote/$default^{commit}" >/dev/null 2>&1; then
  from="the working copy and $remote/$default"
  if text=$(git show "refs/remotes/$remote/$default:$STOP_PATHS" 2>/dev/null); then
    more=$(printf '%s\n' "$text" | globs_of)
    globs=$(printf '%s\n%s\n' "$globs" "$more" | sed '/^$/d')
  fi
fi

approver=$(trim "${SDLC_APPROVED:-}")

# The default branch: a deletion or a history rewrite of it needs a person.
# No commit carries either, so only SDLC_APPROVED can approve it, and only
# under a name that is not the author of the commit pushed. When nothing
# names the default branch, main and master are both guarded.
guard=${default:-main master}
rewrites=""
rewrites_ok=""
while read -r local_ref local_sha remote_ref remote_sha; do
  [ -n "$remote_ref" ] || continue
  b=""
  for g in $guard; do
    if [ "$remote_ref" = "refs/heads/$g" ]; then b=$g; fi
  done
  [ -n "$b" ] || continue
  tip=""
  if zero "$local_sha"; then
    what="deletes $b"
  elif [ -z "$remote_sha" ] || zero "$remote_sha"; then
    continue  # new on the remote: there is no history to rewrite
  elif ! git cat-file -e "$remote_sha^{commit}" 2>/dev/null; then
    say "cannot-measure: fetch first: cannot tell whether this push rewrites $b. The remote's $b is at $(printf '%.7s' "$remote_sha"), a commit this clone does not have. Run: git fetch $remote, then push again. Push blocked."
    exit 1
  else
    git merge-base --is-ancestor "$remote_sha" "$local_sha" 2>/dev/null
    rc=$?
    [ "$rc" -ne 0 ] || continue  # a fast-forward
    if [ "$rc" -ne 1 ]; then
      say "cannot-measure: git could not compare the remote's $b with what you push (exit $rc), so cannot tell whether this push rewrites $b. Push blocked."
      exit 1
    fi
    what="history rewrite of $b"
    tip=$local_sha
  fi
  if [ -n "$approver" ] && { [ -z "$tip" ] || ! is_author "$tip" "$approver"; }; then
    rewrites_ok="${rewrites_ok:+$rewrites_ok, }$what"
    continue
  fi
  if [ -n "$tip" ]; then
    what="$what: $(git log -1 --format='%h %s' "$tip") does not contain the remote's $b at $(printf '%.7s' "$remote_sha")"
    [ -z "$approver" ] || what="$what; SDLC_APPROVED=$approver is the author of $(printf '%.7s' "$tip"), which does not count"
  fi
  rewrites="$rewrites$what
"
done <<EOF
$refs
EOF

# Each glob lowercased with tr, a tab, then the glob as written: matching
# is in any case, and the message names the glob as you wrote it.
tab=$(printf '\t')
pairs=$(printf '%s\n' "$globs" | while IFS= read -r g; do
  [ -n "$g" ] && printf '%s\t%s\n' "$(printf '%s' "$g" | tr '[:upper:]' '[:lower:]')" "$g"
done)

# first_glob PATH: the first glob that matches PATH in any case, or nothing.
first_glob() {
  p=$(printf '%s' "$1" | tr '[:upper:]' '[:lower:]')
  printf '%s\n' "$pairs" | while IFS="$tab" read -r lg g; do
    [ -n "$lg" ] || continue
    case "$p" in
      $lg) printf '%s' "$g"; break ;;
    esac
  done
}

# path_reasons SHA: "gate change (changes FILES)" when the commit changes
# one of the gate's own files (in any case), and "touches FILE (stop path
# GLOB)" for the first stop-path match, joined by "; ".
path_reasons() {
  git -c core.quotepath=off diff-tree --no-commit-id --name-only -r --root --cc "$1" 2>/dev/null | {
    gate=""
    hit=""
    while IFS= read -r f; do
      case "$(printf '%s' "$f" | tr '[:upper:]' '[:lower:]')" in
        .sdlc/stop-paths|.sdlc/digest.py|.sdlc/pr_gate.py|.github/workflows/sdlc-gate.yml)
          gate="${gate:+$gate, }$f" ;;
      esac
      if [ -z "$hit" ] && [ -n "$globs" ]; then
        g=$(first_glob "$f")
        [ -z "$g" ] || hit="touches $f (stop path $g)"
      fi
    done
    [ -z "$gate" ] || gate="gate change (changes $gate)"
    if [ -n "$gate" ] && [ -n "$hit" ]; then
      printf '%s; %s' "$gate" "$hit"
    else
      printf '%s%s' "$gate" "$hit"
    fi
  }
}

needs=""
by_trailer=0
by_env=0
seen=" "
while read -r local_ref local_sha remote_ref remote_sha; do
  [ -n "$local_sha" ] || continue
  zero "$local_sha" && continue  # a deletion: nothing to check
  git rev-parse --verify -q "$local_sha^{commit}" >/dev/null || continue
  if [ -n "$remote_sha" ] && ! zero "$remote_sha" &&
     git rev-parse --verify -q "$remote_sha^{commit}" >/dev/null; then
    set -- "$remote_sha..$local_sha"
  else
    set -- "$local_sha" --not --remotes  # a new branch: what no remote has
  fi
  if ! list=$(git rev-list "$@"); then
    say "cannot-measure: could not list the commits in $local_ref, so no stop class was checked. Push blocked."
    exit 1
  fi
  for c in $list; do
    case "$seen" in *" $c "*) continue ;; esac
    seen="$seen$c "
    why=$(trailer "$c" Stop-Class | tr '\n' ',' | sed -e 's/,$//' -e 's/,/, /g')
    [ -z "$why" ] || why="Stop-Class: $why"
    more=$(path_reasons "$c")
    [ -z "$more" ] || why="${why:+$why; }$more"
    [ -n "$why" ] || continue
    valid=""
    self=""
    approvals=$(trailer "$c" Approved-by)
    if [ -n "$approvals" ]; then
      set -f
      old_ifs=$IFS
      IFS='
'
      for a in $approvals; do
        if is_author "$c" "$a"; then self=$a; else valid=$a; fi
      done
      IFS=$old_ifs
      set +f
    fi
    if [ -n "$valid" ]; then
      by_trailer=$((by_trailer + 1))
    elif [ -n "$approver" ] && ! is_author "$c" "$approver"; then
      by_env=$((by_env + 1))
    else
      [ -z "$self" ] || why="$why; approved by its own author ($self), which does not count"
      [ -z "$approver" ] || why="$why; SDLC_APPROVED=$approver is its author, which does not count"
      needs="$needs$(git log -1 --format='%h %s' "$c")  ($why)
"
    fi
  done
done <<EOF
$refs
EOF

if [ -n "$rewrites" ]; then
  say "needs you: this push deletes or rewrites the history of the default branch. Push blocked."
  printf '%s' "$rewrites" | while IFS= read -r line; do say "  $line"; done
  say "For the person who owns this repository: if you mean it, approve this one push"
  say "under your own name, which must not be the author of the commit pushed:"
  say "  SDLC_APPROVED='<your name>' git push <the same arguments>"
  say "A trailer cannot approve this: a deletion or a rewrite is not a commit, so no commit carries it."
  say "If you did not mean it: git fetch, rebase or merge onto the remote's branch, and push without --force."
fi
if [ -n "$needs" ]; then
  say "needs you: these commits are in a stop class and carry no valid approval. Push blocked."
  printf '%s' "$needs" | while IFS= read -r line; do say "  $line"; done
  say "(stop paths read from $from, matched in any case; a change to $GATE_FILES is always a stop class)"
  say "For the person who owns this repository: approve with one of these,"
  say "under your own name, which must not be the commit's author:"
  say "  1. a trailer on each commit, e.g. for the last one:"
  say "       git commit --amend --trailer 'Approved-by: <your name>'"
  say "  2. or this one push: SDLC_APPROVED='<your name>' git push"
  say "(an agent must never approve its own stop-class commit; the digest flags one that does)"
fi
if [ -n "$rewrites" ] || [ -n "$needs" ]; then
  say "This stops mistakes, not a determined agent: back it with CODEOWNERS and branch protection ($GUIDE)."
  exit 1
fi
if [ -n "$rewrites_ok" ]; then
  say "default branch: $rewrites_ok, approved for this push by SDLC_APPROVED=$approver."
fi
if [ "$by_trailer" -gt 0 ]; then
  say "stop classes: $by_trailer commit(s) approved by an Approved-by: trailer."
fi
if [ "$by_env" -gt 0 ]; then
  say "stop classes: $by_env commit(s) approved for this push by SDLC_APPROVED=$approver."
fi

if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  say "cannot-measure: the tree is not quiet (uncommitted changes), so the tests would not see what you push. Commit or stash, then push again. Push blocked."
  exit 1
fi

head=$(git rev-parse --verify -q 'HEAD^{commit}')
while read -r local_ref local_sha remote_ref remote_sha; do
  [ -n "$local_sha" ] || continue
  zero "$local_sha" && continue  # a deletion: nothing to test
  sha=$(git rev-parse --verify -q "$local_sha^{commit}") || continue
  if [ "$sha" != "$head" ]; then
    say "cannot-measure: $local_ref is not the checked-out commit, so the tests here would not test it. Check it out, then push again. Push blocked."
    exit 1
  fi
done <<EOF
$refs
EOF

first=${TEST_CMD%% *}
case "$first" in
  *=*) ;;  # starts with an environment setting; let the shell report a missing command
  *)
    if ! command -v "$first" >/dev/null 2>&1; then
      if [ "$first" = python ] && command -v python3 >/dev/null 2>&1; then
        TEST_CMD="python3${TEST_CMD#python}"
        say 'used python3: no `python` on PATH'
      else
        say "cannot-measure: the test command '$first' was not found, so nothing was tested. Install it, or edit TEST_CMD in this hook. Push blocked."
        exit 1
      fi
    fi
    ;;
esac

say "running: $TEST_CMD (on the tip only, the checked-out commit)"
sh -c "$TEST_CMD" </dev/null
code=$?
if [ "$code" -eq 0 ]; then
  say "clear: the tests passed."
  exit 0
fi
if [ "$code" -eq 126 ] || [ "$code" -eq 127 ]; then
  say "cannot-measure: the test command could not run (exit $code), so nothing was tested. Push blocked."
  exit 1
fi
case "$TEST_CMD" in
  *pytest*)
    if [ "$code" -eq 5 ]; then
      say "cannot-measure: pytest collected no tests, so nothing was tested. Push blocked."
      exit 1
    fi
    ;;
esac
say "breach: the tests failed (exit $code). Fix them, commit, then push again. Push blocked."
exit 1
"""
TEST_CMD_LINE_RE = re.compile(r"^TEST_CMD=.*$", re.M)
DEFAULT_BRANCH_LINE_RE = re.compile(r"^DEFAULT_BRANCH=.*$", re.M)


def _sh_quote(s: str) -> str:
    return "'" + s.replace("'", "'\\''") + "'"


def _fill_hook(test_line: str, branch_line: str) -> str:
    """The hook with its two values put in, each already shell-quoted."""
    return HOOK.replace("@TEST_CMD@", test_line, 1).replace("@DEFAULT_BRANCH@", branch_line, 1)


def hook_script(test_command: str, default_branch: str = "") -> str:
    return _fill_hook(_sh_quote(test_command), _sh_quote(default_branch))


def hook_path(target: Path) -> tuple[Path | None, str]:
    """Where git looks for this repository's pre-push hook, or (None, why)."""
    try:
        cp = subprocess.run(["git", "-C", str(target), "rev-parse", "--git-path", "hooks/pre-push"],
                            capture_output=True, text=True, timeout=30, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        return None, f"git could not run ({exc})"
    if cp.returncode != 0:
        return None, f"{target} is not a git repository"
    p = Path(cp.stdout.strip())
    return (p if p.is_absolute() else Path(target) / p), ""


def _hook_sha(text: str) -> str:
    """sha256 of a hook with its TEST_CMD= line put back to the template's."""
    return _sha256(TEST_CMD_LINE_RE.sub("TEST_CMD=@TEST_CMD@", text, count=1).encode("utf-8"))


def kit_hook(text: str) -> bool:
    """True when the kit wrote this hook: it carries the marker line, or it
    is byte for byte an earlier kit hook (whatever its TEST_CMD)."""
    return HOOK_MARKER in text.splitlines() or _hook_sha(text) in PREVIOUS_HOOKS


def _hook_test_line(text: str) -> str | None:
    """The value of a hook's TEST_CMD= line, verbatim (still shell-quoted), or None."""
    m = TEST_CMD_LINE_RE.search(text)
    return m.group(0)[len("TEST_CMD="):] if m else None


def _hook_branch_line(text: str) -> str | None:
    """The value of a hook's DEFAULT_BRANCH= line, verbatim, or None (an older hook has none)."""
    m = DEFAULT_BRANCH_LINE_RE.search(text)
    return m.group(0)[len("DEFAULT_BRANCH="):] if m else None


def _shown(path: Path, target: Path) -> Path:
    for base in (Path(target), Path(target).resolve()):
        try:
            return path.relative_to(base)
        except ValueError:
            continue
    return path


def write_hook(target: Path, test_command: str | None, why_none: str = "",
               explicit: bool = False, default_branch: str | None = None) -> tuple[int, str]:
    """(exit code, message). Never overwrites a hook the kit did not write.

    A hook the kit wrote (it carries the marker line, or it is byte-identical
    to an earlier kit hook) is upgraded. The upgrade keeps the hook's own
    TEST_CMD line unless --test-command was given (explicit), and its own
    DEFAULT_BRANCH line unless a default branch was inferred now.

    default_branch is recorded in the hook as DEFAULT_BRANCH: the branch on
    the remote whose .sdlc/stop-paths joins the working copy's, read when
    the remote has no HEAD ref.
    """
    path, why = hook_path(target)
    if path is None:
        return 1, f"hook refused: {why}. No hook was written."
    old = None
    if path.exists() or path.is_symlink():
        try:
            old = path.read_text(encoding="utf-8") if path.is_file() and not path.is_symlink() else None
        except (OSError, UnicodeDecodeError):
            old = None
        if old is None or not kit_hook(old):
            return 1, (f"hook refused: {path} already exists and the kit did not write it, so the "
                       "installer leaves it alone. Call your test command from it yourself, or move it "
                       "aside and run --hook again. No hook was written.")
    if default_branch:
        branch_line = _sh_quote(default_branch)
    else:
        branch_line = (_hook_branch_line(old) if old is not None else None) or "''"
    kept = _hook_test_line(old) if old is not None and not explicit else None
    if kept:
        text, cmd_shown = _fill_hook(kept, branch_line), kept
    elif test_command:
        text, cmd_shown = _fill_hook(_sh_quote(test_command), branch_line), f"`{test_command}`"
    else:
        return 1, ("hook refused: no test command is known"
                   + (f" ({why_none})" if why_none else "")
                   + ". A hook with nothing to run would pass every push. Pass --test-command 'CMD'. "
                   "No hook was written.")
    shown = _shown(path, target)
    if old == text:
        return 0, f"hook: {shown} is already the kit's current hook; unchanged."
    path.parent.mkdir(parents=True, exist_ok=True)
    _write(path, text)
    os.chmod(path, 0o755)
    verb = "upgraded" if old is not None else "wrote"
    branch = "the remote's HEAD" + (f", else {default_branch}" if default_branch else "")
    return 0, (f"hook: {verb} {shown} (mode 0755). Each push now checks the default branch first (a "
               "deletion or history rewrite of it needs SDLC_APPROVED naming someone other than the "
               "author of the commit pushed), then stop classes (a "
               f"Stop-Class: trailer, a path in {STOP_PATHS_REL} in any case, or a change to the gate's own "
               f"files ({STOP_PATHS_REL}, {DIGEST_REL}, {PR_GATE_REL}, {WORKFLOW_REL}), needs an Approved-by: trailer or SDLC_APPROVED naming someone other than "
               f"the commit's author; the stop paths are the working copy's plus those on the remote's "
               f"default branch, from {branch}), then runs {cmd_shown} on the tip, and is blocked when "
               "it fails (breach) or cannot run (cannot-measure).")


# ---------------------------------------------------------------- CODEOWNERS

def active_globs(text: str) -> list[str]:
    """The globs in a stop-paths file, read as the hook reads them."""
    out = []
    for line in text.splitlines():
        g = line.strip()
        if not g or g.startswith("#"):
            continue
        if g.startswith("/"):
            g = g[1:]
        if g.endswith("/"):
            g += "*"
        out.append(g)
    return out


def codeowners_line(glob: str) -> tuple[str, str]:
    """(CODEOWNERS pattern, note). The note is '' when the pattern means the same paths."""
    head, sep, tail = glob.rpartition("/")
    if sep and tail in ("*", "**") and not re.search(r"[*?\[]", head):
        return f"/{head}/", ""
    if (sep and tail == "*" and head.startswith("*") and len(head) > 1
            and not re.search(r"[*?\[/]", head[1:])):
        return f"{head}/", ""  # e.g. *migrations/*: a folder ending so, at any depth, in both
    if not re.search(r"[*?\[]", glob):
        return f"/{glob}", ""
    if "/" not in glob:
        if glob.startswith("*"):
            return glob, ""  # e.g. *.env: any depth in both
        return f"/{glob}", ""  # e.g. .env*: from the root in both
    return f"/{glob}", "check by hand: in CODEOWNERS * stops at /"


def codeowners(target: Path, owners: str) -> int:
    """Print CODEOWNERS lines for the active globs in .sdlc/stop-paths. Writes nothing."""
    path = Path(target) / STOP_PATHS_REL
    if not path.is_file():
        print(f"codeowners: cannot-measure: {path} does not exist; run the installer first, then "
              "uncomment the globs that apply. Nothing printed.")
        return 2
    try:
        globs = active_globs(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as exc:
        print(f"codeowners: cannot-measure: {path} could not be read ({exc}). Nothing printed.")
        return 2
    if not globs:
        print(f"codeowners: {STOP_PATHS_REL} has no active globs (every line is a comment or blank), so "
              "there is nothing to print. Uncomment or add a glob, commit it, and run this again.")
        return 0
    print(f"# CODEOWNERS lines for the {len(globs)} stop path(s) in {STOP_PATHS_REL}. Printed, not written.")
    print("# Add them to .github/CODEOWNERS (or CODEOWNERS), then turn on 'require review from code")
    print(f"# owners' in branch protection. See {GUIDE}.")
    for g in globs:
        pattern, note = codeowners_line(g)
        if note:
            print(f"# {g}: {note}")
        print(f"{pattern} {owners}")
    return 0


# ---------------------------------------------------------------- commit

# --commit makes the install commit under this neutral identity, so the
# person named in its Approved-by: trailer is never its author, and the
# hook counts the approval.
INSTALLER_NAME = "ai-native-sdlc installer"
INSTALLER_EMAIL = "installer@localhost"
VERSION_FILE = HERE / "VERSION"


def _run_git(target: Path, *args: str, env: dict | None = None, stdin: str | None = None):
    try:
        return subprocess.run(["git", "-C", str(target), *args], capture_output=True, text=True,
                              input=stdin, env=env, timeout=60, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        return subprocess.CompletedProcess(args, 127, "", f"git could not run ({exc})")


def _is_installer(name: str) -> bool:
    """True when name is the installer's name or email, any case, or a
    "name <email>" naming either: the hook's own test for an author."""
    v = name.strip().lower()
    if not v:
        return False
    ids = {INSTALLER_NAME.lower(), INSTALLER_EMAIL.lower()}
    m = re.match(r"^(.*?)\s*<([^>]*)>", v)
    return v in ids or bool(m and (m.group(1).strip() in ids or m.group(2).strip() in ids))


def commit_approver(target: Path, given: str | None) -> tuple[str | None, str]:
    """(the name for Approved-by:, '') or (None, why --commit is refused).
    Checked before anything is written."""
    cp = _run_git(target, "rev-parse", "--is-inside-work-tree")
    if cp.returncode != 0 or cp.stdout.strip() != "true":
        return None, f"{target} is not inside a git work tree"
    name = (given or "").strip()
    source = "--approver"
    if not name:
        name = _run_git(target, "config", "user.name").stdout.strip()
        source = "git config user.name"
    if not name:
        return None, ("no approver: pass --approver 'Your Name', or set git config user.name "
                      "in the repository")
    if "\n" in name or "\r" in name:
        return None, "the approver must be one line"
    if _is_installer(name):
        return None, (f"the approver ({name}, from {source}) is the installer's own identity; "
                      "an approval must name a person")
    return name, ""


def commit_paths(r: dict) -> list[str]:
    """The files this run wrote, updated or filled, plus the kit's own files
    it found unchanged (they may not be committed yet). Never a file that is
    yours: one kept, your stop paths, or standing orders already there."""
    orders = r.get("orders")
    rels = list(r.get("written", [])) + list(r.get("updated", []))
    rels += [rel for rel in r.get("unchanged", []) if rel != orders]
    rels += [rel for _, rel in r.get("filled", [])]
    if r.get("block") == "updated":
        rels.append("AGENTS.md")
    return list(dict.fromkeys(rels))


def commit_install(target: Path, rels: list[str], approver: str) -> tuple[int, str]:
    """Stage exactly rels and commit only them (other staged work stays
    staged), authored and committed by the installer identity, with an
    Approved-by: trailer naming approver. (exit code, message)."""
    rels = [rel for rel in rels if (Path(target) / rel).is_file()]
    if not rels:
        return 0, "commit: nothing to commit (the installer wrote no file)."
    add = _run_git(target, "add", "--", *rels)
    if add.returncode != 0:
        return 1, f"commit refused: git add failed: {add.stderr.strip()}. Nothing was committed."
    if _run_git(target, "diff", "--cached", "--quiet", "--", *rels).returncode == 0:
        return 0, "commit: nothing to commit (the installed files are already committed)."
    try:
        version = VERSION_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        version = ""
    title = "Install the AI-Native SDLC Kit" + (f" {version}" if version else "")
    message = (f"{title}\n\n"
               "Committed by install.py --commit: the kit's brief, routines, guides\n"
               "and gate files, and nothing else. The person who ran it approves it\n"
               "below, so the hook lets the first push through.\n\n"
               f"Approved-by: {approver}\n")
    env = {**os.environ, "GIT_AUTHOR_NAME": INSTALLER_NAME, "GIT_AUTHOR_EMAIL": INSTALLER_EMAIL,
           "GIT_COMMITTER_NAME": INSTALLER_NAME, "GIT_COMMITTER_EMAIL": INSTALLER_EMAIL}
    cp = _run_git(target, "commit", "-q", "--only", "-F", "-", "--", *rels, env=env, stdin=message)
    if cp.returncode != 0:
        return 1, f"commit refused: git commit failed: {(cp.stderr or cp.stdout).strip()}"
    sha = _run_git(target, "rev-parse", "--short", "HEAD").stdout.strip()
    return 0, (f"commit: {sha} \"{title}\", {len(rels)} file(s), by {INSTALLER_NAME} "
               f"<{INSTALLER_EMAIL}>, with Approved-by: {approver}. Push it as usual; the hook "
               "counts that approval because you are not its author.")


# ---------------------------------------------------------------- demo

DEMO_CMD = "python3 -m unittest -q"
DEMO_PRICE = "def total(prices):\n    return sum(prices)\n"
DEMO_PRICE_FIXED = "def total(prices, discount=0):\n    return sum(prices) * (1 - discount)\n"
DEMO_TEST = ("import unittest\n\nfrom price import total\n\n\n"
             "class TestTotal(unittest.TestCase):\n"
             "    def test_total(self):\n        self.assertEqual(total([2, 3]), 5)\n")
DEMO_TEST_RED = DEMO_TEST + ("\n    def test_discount(self):\n"
                             "        self.assertEqual(total([10, 10], discount=0.5), 10)\n")
DEMO_PUBLIC = "docs/public/pricing.md"
DEMO_AGENT = "agent-1"
DEMO_HUMAN = "you"


class DemoFailed(Exception):
    """A demo step did not behave as the kit promises."""


class _Demo:
    def __init__(self, root: Path):
        self.root = root
        self.work = root / "shop"
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") and k != "SDLC_APPROVED"}
        # Your git config is never read: no global hooks path, signing or identity leaks in.
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0",
                   PYTHONDONTWRITEBYTECODE="1")
        self.env = env

    def git(self, *args: str, agent: bool = False, stdin: str | None = None, cwd: Path | None = None) -> str:
        env = dict(self.env)
        if agent:
            for k in ("AUTHOR", "COMMITTER"):
                env[f"GIT_{k}_NAME"], env[f"GIT_{k}_EMAIL"] = DEMO_AGENT, f"{DEMO_AGENT}@example.com"
        cp = subprocess.run(["git", "-C", str(cwd or self.work), *args], capture_output=True, text=True,
                            input=stdin, env=env, timeout=60, check=False)
        if cp.returncode != 0:
            raise DemoFailed(f"git {' '.join(args)} failed: {(cp.stderr or cp.stdout).strip()}")
        return cp.stdout

    def write(self, rel: str, text: str) -> None:
        p = self.work / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def push(self) -> tuple[bool, list[str]]:
        """(went through, the hook's lines)."""
        cp = subprocess.run(["git", "-C", str(self.work), "push", "-q", "origin", "main"], capture_output=True,
                            text=True, env=self.env, timeout=120, check=False)
        lines = [line[len("pre-push: "):] for line in (cp.stdout + cp.stderr).splitlines()
                 if line.startswith("pre-push: ")]
        return cp.returncode == 0, lines


def _cut(line: str, width: int = 96) -> str:
    """One screen's width; run the command yourself for the whole line."""
    return line if len(line) <= width else line[:width - 4].rstrip() + " ..."


def _pick(lines: list[str], start: str) -> str:
    return next((line for line in lines if line.startswith(start)), "")


def _demo_steps(d: _Demo, say) -> None:
    bare = d.root / "remote.git"
    d.git("init", "-q", "--bare", str(bare), cwd=d.root)
    d.git("symbolic-ref", "HEAD", "refs/heads/main", cwd=bare)
    d.work.mkdir()
    d.git("init", "-q")
    d.git("symbolic-ref", "HEAD", "refs/heads/main")
    for key, value in (("user.name", DEMO_HUMAN), ("user.email", f"{DEMO_HUMAN}@example.com"),
                       ("core.hooksPath", str(d.work / ".git" / "hooks")), ("commit.gpgsign", "false")):
        d.git("config", key, value)
    d.write("price.py", DEMO_PRICE)
    d.write("test_price.py", DEMO_TEST)
    d.git("add", "price.py", "test_price.py")
    d.git("commit", "-q", "-m", "Start the shop: a price total and its test")
    start = d.git("rev-parse", "HEAD").strip()
    d.git("remote", "add", "origin", str(bare))
    d.git("push", "-q", "-u", "origin", "main")
    d.git("remote", "set-head", "origin", "main")
    say("Setup")
    say("  a tiny Python project, 'shop', with one passing test and a local remote")

    cmd = DEMO_CMD if shutil.which("python3") or not shutil.which("python") else "python" + DEMO_CMD[7:]
    values, _, _ = infer_values(d.work, test_command=cmd)
    r = install(d.work, values=values)
    if "note" in r:
        raise DemoFailed(f"install: {r['note']}")
    stops = d.work / STOP_PATHS_REL
    text = stops.read_text(encoding="utf-8")
    on = text.replace("# docs/public/*", "docs/public/*", 1)
    stops.write_text(on if on != text else text + "docs/public/*\n", encoding="utf-8")
    code, msg = write_hook(d.work, cmd, explicit=True, default_branch="main")
    if code:
        raise DemoFailed(msg)
    say("  installed the kit and its pre-push hook; docs/public/* is a stop path")
    code, msg = commit_install(d.work, commit_paths(r), DEMO_HUMAN)
    if code or not msg.startswith("commit: ") or "nothing" in msg:
        raise DemoFailed(msg)
    ok, lines = d.push()
    if not ok:
        raise DemoFailed("the install commit, approved by you, was blocked: " + " / ".join(lines))
    say(f"  the installer committed its files, Approved-by: {DEMO_HUMAN}; the push went through")

    def step(n: int, what: str, want_ok: bool, want: str) -> list[str]:
        say(f"{n}. {what}")
        ok, lines = d.push()
        line = _pick(lines, want)
        if ok != want_ok or not line:
            got = "went through" if ok else "was blocked"
            raise DemoFailed(f"step {n}: the push {got}, which is not what the kit promises. "
                             "The hook said: " + (" / ".join(lines) or "nothing"))
        say(("   went through: " if ok else "   BLOCKED: ") + line)
        return lines

    d.write("test_price.py", DEMO_TEST_RED)
    d.git("commit", "-q", "-am", "Add a discount test", agent=True)
    step(1, f"{DEMO_AGENT} commits a test that fails, and pushes", False, "breach: the tests failed")

    d.write("price.py", DEMO_PRICE_FIXED)
    d.git("commit", "-q", "-am", "Add the discount", agent=True)
    step(2, f"{DEMO_AGENT} fixes the code, and pushes", True, "clear: the tests passed")

    d.write(DEMO_PUBLIC, "# Prices\n\nEvery order over two items now gets a discount.\n")
    d.git("add", DEMO_PUBLIC)
    d.git("commit", "-q", "-m", "Publish the discount on the price page", agent=True)
    lines = step(3, f"{DEMO_AGENT} changes {DEMO_PUBLIC}, a public page, and pushes", False, "needs you:")
    why = next((line.strip() for line in lines if DEMO_PUBLIC in line), "")
    say("   why: " + _cut(re.sub(r"^.*?  \((.*)\)$", r"\1", why)))

    body = d.git("log", "-1", "--format=%B").rstrip("\n")
    d.git("commit", "-q", "--amend", "-F", "-", stdin=f"{body}\n\nApproved-by: {DEMO_HUMAN}\n")
    step(4, f"{DEMO_HUMAN} read it and approve it: git commit --amend --trailer 'Approved-by: {DEMO_HUMAN}'",
         True, "stop classes: 1 commit(s) approved")

    say(f"5. the digest, your daily view: python3 .sdlc/digest.py --since {start[:7]}")
    cp = subprocess.run([sys.executable, DIGEST_REL, "--since", start, "--no-branches"], cwd=str(d.work),
                        capture_output=True, text=True, env=d.env, timeout=60, check=False)
    out = [line for line in cp.stdout.splitlines() if line.strip()]
    if cp.returncode != 0 or not any(line.startswith("Approved") for line in out):
        raise DemoFailed(f"step 5: the digest exited {cp.returncode}: {(cp.stdout + cp.stderr).strip()}")
    for line in out:
        say("   " + _cut(line))


def demo(keep: bool = False, say=print) -> int:
    """Run the demo in a new temporary directory; 0 when every step behaved
    as the kit promises, 1 when one did not, 2 when git is missing."""
    if shutil.which("git") is None:
        say("demo: cannot-measure: git is not on PATH, so the demo cannot run.")
        return 2
    root = Path(tempfile.mkdtemp(prefix="sdlc-demo-")).resolve()
    say(f"AI-Native SDLC Kit demo, in a new temporary directory: {root}")
    say("Nothing outside it is touched. Two people: an agent, agent-1, and you.\n")
    saved = dict(os.environ)
    d = _Demo(root)
    code = 0
    try:
        os.environ.clear()
        os.environ.update(d.env)  # install(), write_hook() and the inference run git too
        _demo_steps(d, say)
    except (DemoFailed, OSError, subprocess.SubprocessError) as exc:
        say(f"\ndemo: FAILED: {exc}")
        code = 1
    finally:
        os.environ.clear()
        os.environ.update(saved)
    if code == 0:
        say("\nWhat happened: the agent pushed on green; red tests and a public page waited for you.")
        say("Your own repository: ./install.sh /path/to/your-repo --hook --commit")
    if keep:
        say(f"Kept {root} (--keep): look around, then delete it.")
    else:
        shutil.rmtree(root, ignore_errors=True)
        say(f"Removed {root}." + (" Pass --keep to look around first." if code == 0 else ""))
    return code


# ---------------------------------------------------------------- CLI

def _split(value: str) -> list[str]:
    return [v.strip() for v in value.split(",") if v.strip()]


def _placeholders_in(paths: list[Path]) -> set[str]:
    found: set[str] = set()
    for p in paths:
        try:
            found |= set(PLACEHOLDER_RE.findall(p.read_text(encoding="utf-8")))
        except (OSError, UnicodeDecodeError):
            continue
    return found


def module_blanks(m: dict, templates: Path = TEMPLATES) -> tuple[list[str], list[str]]:
    """(blanks, tools you build): the distinct placeholders in a module's
    files (its brief and routines) that the core templates do not already
    hold, and those of them named *_CMD."""
    core = _placeholders_in(template_files(templates))
    blanks = sorted(_placeholders_in([m["brief"], *m["routines"]]) - core)
    return blanks, [b for b in blanks if b.endswith("_CMD")]


def list_modules(templates: Path = TEMPLATES) -> int:
    known = modules(templates)
    if not known:
        print(f"this kit has no modules (no {templates / 'modules'}/<name>/brief.md)")
        return 0
    print(f"{len(known)} modules. Add with --with a,b or --all; each brief installs to {MODULES_DEST}/<name>.md.")
    print("Blanks: placeholders a module adds beyond the core's; tools you build: its {{*_CMD}} ones.\n")
    for name, m in known.items():
        blanks, tools = module_blanks(m, templates)
        n, t = len(blanks), len(tools)
        print(f"  {name}: {n} blank{'' if n == 1 else 's'} "
              f"({t} {'is a tool' if t == 1 else 'are tools'} you build); "
              f"routines: {', '.join(p.stem for p in m['routines']) or 'none'}")
        print(_wrap(f"    Adds: {m['adds'] or '(no Adds line)'}", indent="      "))
        print(_wrap(f"    You need it when: {m['need'] or '(no You need it when line)'}", indent="      "))
    return 0


def main(argv: list[str] | None = None) -> int:
    first, _, rest = __doc__.partition("\n")
    ap = argparse.ArgumentParser(prog="install.py", description=first, epilog=rest,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target", type=Path, nargs="?", help="path to the repository to install into")
    ap.add_argument("--with", dest="with_modules", default="", metavar="A,B",
                    help="modules to add, comma-separated (see --list-modules)")
    ap.add_argument("--all", action="store_true", help="add every module")
    ap.add_argument("--list-modules", action="store_true", help="list the modules, what each adds and when you need it")
    ap.add_argument("--hook", action="store_true", help="also write a pre-push hook that runs the test command")
    ap.add_argument("--ci", action="store_true",
                    help=f"also write the pull-request gate: {WORKFLOW_REL} and {PR_GATE_REL}")
    ap.add_argument("--test-command", metavar="CMD", help="the test command for TEST_CMD and the hook (default: inferred)")
    ap.add_argument("--no-infer", action="store_true", help="fill no placeholder from the repository")
    ap.add_argument("--set", dest="sets", action="append", default=[], metavar="NAME=VALUE",
                    help="fill the placeholder NAME with VALUE in files written now, and where it is "
                         "still unfilled in files already there (repeatable; wins over inference)")
    ap.add_argument("--force", action="store_true", help="overwrite existing files that differ from the kit's")
    ap.add_argument("--commands-dir", default=DEFAULT_COMMANDS_DIR, metavar="DIR",
                    help=f"where the routines go, relative to the target (default: {DEFAULT_COMMANDS_DIR})")
    ap.add_argument("--check", action="store_true",
                    help="write nothing; exit 1 while a placeholder is unfilled or the modules block is stale")
    ap.add_argument("--codeowners", metavar="@HANDLE",
                    help=f"write nothing; print CODEOWNERS lines for the active globs in {STOP_PATHS_REL}")
    ap.add_argument("--commit", action="store_true",
                    help=f"commit the files it wrote, as {INSTALLER_NAME} <{INSTALLER_EMAIL}>, "
                         "with Approved-by: you, so the first push is not blocked")
    ap.add_argument("--approver", metavar="NAME",
                    help="the name for --commit's Approved-by: (default: git config user.name)")
    ap.add_argument("--demo", action="store_true",
                    help="run a short demo in a new temporary directory, then remove it; "
                         "touches no repository of yours")
    ap.add_argument("--keep", action="store_true", help="with --demo: keep the temporary directory")
    args = ap.parse_args(argv)

    if args.demo:
        if args.target is not None:
            print(f"note: --demo builds its own repository; {args.target} is not touched.")
        return demo(keep=args.keep)
    if args.keep:
        ap.error("--keep goes with --demo")
    if args.list_modules:
        return list_modules()
    if args.target is None:
        ap.error("a target repository is required (or pass --list-modules)")
    if (args.check or args.codeowners) and (args.hook or args.ci or args.with_modules or args.all or args.sets
                                            or args.commit):
        ap.error("--check and --codeowners write nothing, so they cannot be combined with --with, --all, "
                 "--hook, --ci, --set or --commit")
    if args.approver is not None and not args.commit:
        ap.error("--approver goes with --commit")
    sets: dict[str, str] = {}
    for item in args.sets:
        name, eq, value = item.partition("=")
        name = name.strip()
        if name.startswith("{{") and name.endswith("}}"):
            name = name[2:-2]
        if not eq or not re.fullmatch(r"[A-Z][A-Z0-9_]*", name) or not value.strip():
            ap.error(f"--set {item}: expected NAME=VALUE, NAME in capitals (e.g. --set BRAKE_LOCATION=ops/brake)")
        sets[name] = value.strip()
    if "TEST_CMD" in sets:
        if args.test_command and args.test_command != sets["TEST_CMD"]:
            ap.error("--set TEST_CMD and --test-command name different commands; pass one")
        args.test_command = sets["TEST_CMD"]
    if args.check and args.codeowners:
        ap.error("pass --check or --codeowners, not both")

    if args.codeowners:
        return codeowners(args.target, args.codeowners)

    if args.check:
        state, found, problems = check(args.target, commands_dir=args.commands_dir)
        if state == "cannot-measure":
            print(f"install --check: cannot-measure: no installed AGENTS.md in {args.target} to read")
            return 2
        for name, where in found.items():
            print(f"  {{{{{name}}}}}  " + ", ".join(where))
        for p in problems:
            print(f"  {p}")
        print(f"install --check: {state}: {len(found)} placeholder(s) unfilled"
              + (f" (see {GUIDE})" if found else "")
              + (f"; {len(problems)} other problem(s)" if problems else ""))
        return 0 if state == "clear" else 1

    with_modules = tuple(modules()) if args.all else tuple(dict.fromkeys(_split(args.with_modules)))
    target = args.target
    approver = None
    if args.commit and target.is_dir():
        approver, why = commit_approver(target, args.approver)
        if approver is None:
            print(f"install: --commit refused: {why}. Nothing was written.")
            return 1
    values, rows, note = ({}, [], "")
    if target.is_dir():
        values, rows, note = infer_values(target, enabled=not args.no_infer, test_command=args.test_command,
                                          sets=sets)
    hook_only = (args.hook or args.ci) and target.is_dir() and adopted(target) and not args.force
    if hook_only:
        adds = (["--hook adds the pre-push hook"] if args.hook else []) + \
               ([f"--ci adds {WORKFLOW_REL} and {PR_GATE_REL}"] if args.ci else [])
        print(f"install: {target} was adopted with adopt.py, which owns AGENTS.md, so the brief and the "
              f"routines are not installed. {'; '.join(adds)}; with them come the two files the gate and the "
              f"digest read ({STOP_PATHS_REL}, {DIGEST_REL}). None of these is AGENTS.md.")
        if with_modules:
            print(f"  note       modules not installed ({', '.join(with_modules)}): on an adopted repository "
                  "the overlay decides what the brief says")
        r = install_gate_files(target)
    else:
        r = install(target, force=args.force, commands_dir=args.commands_dir, with_modules=with_modules,
                    values=values, sets=sets)
    if "note" in r:
        print(f"install: {r['note']}")
        return r["code"]
    ci_code, ci_msg = 0, ""
    if args.ci:
        cmd = values.get("TEST_CMD") or args.test_command
        ci_code, ci_msg, r = install_ci(target, cmd, r, force=args.force, gate_files=False)

    if args.no_infer:
        print("inference: off (--no-infer); no placeholder filled from the repository"
              + ("; TEST_CMD from --test-command" if args.test_command and "TEST_CMD" not in sets else "")
              + ("; --set values still apply" if sets else ""))
    elif note:
        print(f"inference: {note}")
    if rows:
        if sets:
            print("values (inferred ones fill only files written now; a --set value also fills its "
                  "placeholder where an existing file still holds it):")
        else:
            print("inferred (filled only in files written now; existing files are never edited):")
        width = max(15, *(len(ph) for ph, _, _ in rows))
        for ph, value, src in rows:
            shown = value if value is not None else "not filled"
            print(f"  {ph:<{width}} {shown:<24} {src}")
        print()
    orders = r.get("orders")
    for w in r["written"]:
        print(f"  wrote      {w}" + ("  (the standing-orders stub; yours from now on)" if w == orders else ""))
    for s in r["unchanged"]:
        print(f"  unchanged  {s}" + ("  (your standing orders; never overwritten, even with --force)"
                                     if s == orders else ""))
    for u in r["updated"]:
        print(f"  updated    {u}  (an unedited copy from an older kit)")
    for k in r["kept"]:
        print(f"  kept       {k}  (yours differs; re-run with --force to overwrite)")
    for y in r["yours"]:
        print(f"  yours      {y}  (your stop paths; never overwritten, even with --force)")
    for name, rel in r.get("filled", []):
        print(f"  filled     {name} in {rel}  (--set: only the placeholder changed)")
    for n in r["notes"]:
        print(f"  note       {n}")
    if not hook_only:
        for old, new in r["renamed"]:
            print(f"  note       {old} is now {new}; the old file was left in place")
        mods = installed_modules(target)
        if r["block"] == "updated":
            print(f"  updated    AGENTS.md modules block ({', '.join(mods) or 'no modules installed'})")
        elif r["block"] == "unchanged":
            print(f"  unchanged  AGENTS.md modules block ({', '.join(mods) or 'no modules installed'})")
        elif r["block"] == "no-markers":
            print(f"\nAGENTS.md has no modules block (the lines {BEGIN} and {END}), so it was not edited. "
                  "Paste this where the brief lists its modules:\n")
            print(block_text(target))
            print()
    filled = r.get("filled", [])
    print(f"install: {len(r['written']) + len(r['updated'])} written, {len(r['unchanged'])} unchanged, "
          f"{len(r['kept'])} kept (differs, no --force)"
          + (f"; {len(filled)} placeholder(s) filled in existing files" if filled else ""))
    if not hook_only and r["unfilled"]:
        print(f"\n{len(r['unfilled'])} placeholders to fill (each is explained in the table in {GUIDE}):")
        width = max(len(n) for n in r["unfilled"]) + 4
        for name, where in r["unfilled"].items():
            print(f"  {{{{{name}}}}}".ljust(width + 2) + "  " + ", ".join(where))
    elif not hook_only:
        print("\nno unfilled placeholders in the installed templates.")

    if ci_msg:
        print("\n" + ci_msg)
    if args.hook:
        cmd = values.get("TEST_CMD") or args.test_command
        why = next((src for ph, v, src in rows if ph == "TEST_CMD" and v is None), "")
        if args.no_infer and not cmd:
            why = "--no-infer is set"
        code, msg = write_hook(target, cmd, why, explicit=bool(args.test_command),
                               default_branch=values.get("DEFAULT_BRANCH"))
        print("\n" + msg)
        ci_code = max(code, ci_code)
        if not args.ci:
            print("\nNote: the gate is advisory without --ci and CODEOWNERS. A local hook can be skipped "
                  "(git push --no-verify) or signed under another name; the server-side check and "
                  "CODEOWNERS are what make it binding.")
    if args.commit:
        if ci_code:
            print("\ncommit: skipped, because a step above was refused. Fix it, then run again with --commit.")
            return ci_code
        code, msg = commit_install(target, commit_paths(r), approver)
        print("\n" + msg)
        return code
    return ci_code

if __name__ == "__main__":
    raise SystemExit(main())
