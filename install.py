#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""install.py: copy the kit's core brief, routines and guides into a repository.

    ./install.sh <target-repo>                      # the core: idempotent
    ./install.sh <target-repo> --with done,fleet    # add modules
    ./install.sh <target-repo> --all                # add every module
    ./install.sh --list-modules                     # what each module adds
    ./install.sh <target-repo> --hook               # write a pre-push hook
    ./install.sh <target-repo> --check              # write nothing; fail while placeholders remain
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

Modules block: AGENTS.md holds a block between <!-- sdlc:modules:begin -->
and <!-- sdlc:modules:end -->. The installer rewrites only the text between
those two lines, listing every module installed in the target, its file, and
when to read it. If the lines are missing, it prints the block to paste and
edits nothing.

Inference: it reads the target (through sdlc/infer.py beside this file) and
fills PROJECT_NAME, DEFAULT_BRANCH and TEST_CMD, but only when the value is
found with confidence, and only in files it is writing now. It never edits an
existing file to fill a value. Each value is printed with its source.
--no-infer turns this off.

Hook: --hook writes a pre-push hook (POSIX sh, mode 0755) that runs the test
command and blocks the push when the tests fail (breach) and when the command
cannot run or the tree is not quiet (cannot-measure). The hook needs no kit
and no pip. It refuses when a pre-push hook already exists, and when no test
command is known (pass --test-command).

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

A repository already adopted with adopt.py (it has .sdlc/edition.json) is
refused, because both paths write AGENTS.md; pass --force to switch paths
on purpose.

Exit: 0 installed (or nothing to do); 1 the target is not a directory,
--commands-dir leaves the target, a module name is unknown, the target was
adopted with adopt.py, or the hook was refused; 2 the kit is incomplete (no
templates/ or no docs/), so nothing was installed.

This is the prose path. For the tool path (infer the repo, render a one-page
AGENTS.md from rules as data, and grade it with the doctor), see adopt.py and
sdlc/README.md. Both write AGENTS.md, so pick one owner for that file.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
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
# Routines the kit renamed. Old copies in a target are reported, never deleted.
RENAMED = {"sub-qb.md": "coordinator.md"}  # kit-check: allow-retired-term
PLACEHOLDER_RE = re.compile(r"\{\{([A-Z][A-Z0-9_]*)\}\}")
BEGIN = "<!-- sdlc:modules:begin -->"
END = "<!-- sdlc:modules:end -->"
BLOCK_RE = re.compile(re.escape(BEGIN) + r".*?" + re.escape(END), re.S)
# Placeholder -> the sdlc.infer key that can fill it.
INFERABLE = {"PROJECT_NAME": "project_name", "DEFAULT_BRANCH": "default_branch", "TEST_CMD": "test_command"}
TEMPLATE_KINDS = ("template", "module")


# ---------------------------------------------------------------- the kit

def template_files(templates: Path = TEMPLATES) -> list[Path]:
    """Every core template, sorted. [] when templates/ is absent."""
    if not templates.is_dir():
        return []
    out = sorted(p for p in templates.glob("*.md") if p.is_file() and p.name not in SKIP_NAMES)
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
    """The text after '**<label>:**' on its own line, or ''."""
    m = re.search(r"^\*\*%s:\*\*\s*(.+?)\s*$" % re.escape(label), text, re.M)
    return m.group(1) if m else ""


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


def _python_on_path(cmd: str) -> tuple[str, str]:
    """Use python3 for a 'python ...' command when only python3 is on PATH."""
    if re.match(r"^python(\s|$)", cmd) and shutil.which("python") is None and shutil.which("python3"):
        return "python3" + cmd[len("python"):], " (python3: no python on PATH)"
    return cmd, ""


def infer_values(target: Path, enabled: bool = True, test_command: str | None = None):
    """(values to fill, report rows (placeholder, value or None, source or reason), note)."""
    values: dict[str, str] = {}
    rows: list[tuple[str, str | None, str]] = []
    note = ""
    found = {}
    if enabled:
        mod = _load_infer()
        if mod is None:
            note = "inference unavailable: sdlc/infer.py is not beside install.py"
        else:
            try:
                found = mod.infer(target)
            except Exception as exc:  # inference never blocks an install
                note = f"inference failed ({type(exc).__name__}: {exc})"
    for ph, key in INFERABLE.items():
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
        value, extra = v.value, ""
        if key == "test_command":
            value, extra = _python_on_path(value)
        values[ph] = value
        rows.append((ph, value, v.source + extra))
    return values, rows, note


def fill(text: str, values: dict[str, str]) -> str:
    for name, value in values.items():
        text = text.replace("{{" + name + "}}", value)
    return text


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


def install(target: Path, force: bool = False, templates: Path = TEMPLATES, docs: Path = DOCS,
            commands_dir: str = DEFAULT_COMMANDS_DIR, with_modules: tuple = (),
            values: dict | None = None) -> dict:
    """Copy the core, the named modules and the guides into target.

    Returns {'written', 'unchanged', 'kept', 'renamed', 'unfilled', 'block'}
    (paths relative to the target), plus 'note' and 'code' when nothing was
    installed. `values` fills placeholders, only in files written now.
    """
    values = values or {}
    result = {"written": [], "unchanged": [], "kept": [], "renamed": [], "unfilled": {}, "block": ""}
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
    if (target / ".sdlc" / "edition.json").exists() and not force:
        result.update(note=f"{target} was adopted with adopt.py (.sdlc/edition.json), and both paths "
                           "write AGENTS.md; pick one owner. Edit .sdlc/overlay.yaml and re-run adopt.py, "
                           "or pass --force to switch to the prose path on purpose. Nothing installed", code=1)
        return result
    files = plan(templates, docs, cdir, tuple(with_modules))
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
    shipped = {PurePosixPath(rel).name for _, rel, kind in files if kind in TEMPLATE_KINDS}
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

HOOK = r"""#!/bin/sh
# pre-push hook written by the AI-Native SDLC Kit installer (install.sh --hook).
#
# The core push gate: your test command passes on a quiet tree. This hook
# needs no kit and no pip. It blocks the push on breach (the tests fail) and
# on cannot-measure (the command cannot run, the tree is not quiet, or the
# commit pushed is not the one checked out). To change the command, edit
# TEST_CMD below.
TEST_CMD=@TEST_CMD@

say() { printf 'pre-push: %s\n' "$*" >&2; }

top=$(git rev-parse --show-toplevel 2>/dev/null) || {
  say "cannot-measure: not inside a git work tree, so nothing was tested. Push blocked."
  exit 1
}
cd "$top" || exit 1

if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  say "cannot-measure: the tree is not quiet (uncommitted changes), so the tests would not see what you push. Commit or stash, then push again. Push blocked."
  exit 1
fi

head=$(git rev-parse --verify -q 'HEAD^{commit}')
while read -r local_ref local_sha remote_ref remote_sha; do
  case "$local_sha" in
    *[!0]*) ;;
    *) continue ;;  # a deletion: nothing to test
  esac
  sha=$(git rev-parse --verify -q "$local_sha^{commit}") || continue
  if [ "$sha" != "$head" ]; then
    say "cannot-measure: $local_ref is not the checked-out commit, so the tests here would not test it. Check it out, then push again. Push blocked."
    exit 1
  fi
done

first=${TEST_CMD%% *}
case "$first" in
  *=*) ;;  # starts with an environment setting; let the shell report a missing command
  *)
    if ! command -v "$first" >/dev/null 2>&1; then
      if [ "$first" = python ] && command -v python3 >/dev/null 2>&1; then
        TEST_CMD="python3${TEST_CMD#python}"
      else
        say "cannot-measure: the test command '$first' was not found, so nothing was tested. Install it, or edit TEST_CMD in this hook. Push blocked."
        exit 1
      fi
    fi
    ;;
esac

say "running: $TEST_CMD"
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


def _sh_quote(s: str) -> str:
    return "'" + s.replace("'", "'\\''") + "'"


def hook_script(test_command: str) -> str:
    return HOOK.replace("@TEST_CMD@", _sh_quote(test_command))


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


def write_hook(target: Path, test_command: str | None, why_none: str = "") -> tuple[int, str]:
    """(exit code, message). Never overwrites a hook."""
    if not test_command:
        return 1, ("hook refused: no test command is known"
                   + (f" ({why_none})" if why_none else "")
                   + ". A hook with nothing to run would pass every push. Pass --test-command 'CMD'. "
                   "No hook was written.")
    path, why = hook_path(target)
    if path is None:
        return 1, f"hook refused: {why}. No hook was written."
    if path.exists() or path.is_symlink():
        return 1, (f"hook refused: {path} already exists, and the installer never overwrites a hook. "
                   "Remove it or call the test command from it yourself. No hook was written.")
    path.parent.mkdir(parents=True, exist_ok=True)
    _write(path, hook_script(test_command))
    os.chmod(path, 0o755)
    shown = path
    for base in (Path(target), Path(target).resolve()):
        try:
            shown = path.relative_to(base)
            break
        except ValueError:
            continue
    return 0, (f"hook: wrote {shown} (mode 0755). Each push now runs `{test_command}` and is blocked "
               "when it fails (breach) or cannot run (cannot-measure).")


# ---------------------------------------------------------------- CLI

def _split(value: str) -> list[str]:
    return [v.strip() for v in value.split(",") if v.strip()]


def list_modules(templates: Path = TEMPLATES) -> int:
    known = modules(templates)
    if not known:
        print(f"this kit has no modules (no {templates / 'modules'}/<name>/brief.md)")
        return 0
    print(f"{len(known)} modules. Add with --with a,b or --all; each brief installs to {MODULES_DEST}/<name>.md.\n")
    for name, m in known.items():
        print(f"  {name}")
        print(f"    Adds: {m['adds'] or '(no Adds line)'}")
        print(f"    You need it when: {m['need'] or '(no You need it when line)'}")
        print(f"    Routines: {', '.join(p.stem for p in m['routines']) or 'none'}")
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
    ap.add_argument("--test-command", metavar="CMD", help="the test command for TEST_CMD and the hook (default: inferred)")
    ap.add_argument("--no-infer", action="store_true", help="fill no placeholder from the repository")
    ap.add_argument("--force", action="store_true", help="overwrite existing files that differ from the kit's")
    ap.add_argument("--commands-dir", default=DEFAULT_COMMANDS_DIR, metavar="DIR",
                    help=f"where the routines go, relative to the target (default: {DEFAULT_COMMANDS_DIR})")
    ap.add_argument("--check", action="store_true",
                    help="write nothing; exit 1 while a placeholder is unfilled or the modules block is stale")
    args = ap.parse_args(argv)

    if args.list_modules:
        return list_modules()
    if args.target is None:
        ap.error("a target repository is required (or pass --list-modules)")
    if args.check and (args.hook or args.with_modules or args.all):
        ap.error("--check writes nothing, so it cannot be combined with --with, --all or --hook")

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
    values, rows, note = ({}, [], "")
    if target.is_dir():
        values, rows, note = infer_values(target, enabled=not args.no_infer, test_command=args.test_command)
    r = install(target, force=args.force, commands_dir=args.commands_dir, with_modules=with_modules, values=values)
    if "note" in r:
        print(f"install: {r['note']}")
        return r["code"]

    if args.no_infer:
        print("inference: off (--no-infer); no placeholder filled from the repository"
              + ("; TEST_CMD from --test-command" if args.test_command else ""))
    elif note:
        print(f"inference: {note}")
    if rows:
        print("inferred (filled only in files written now; existing files are never edited):")
        for ph, value, src in rows:
            shown = value if value is not None else "not filled"
            print(f"  {ph:<15} {shown:<24} {src}")
        print()
    for w in r["written"]:
        print(f"  wrote      {w}")
    for s in r["unchanged"]:
        print(f"  unchanged  {s}")
    for k in r["kept"]:
        print(f"  kept       {k}  (yours differs; re-run with --force to overwrite)")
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
    print(f"install: {len(r['written'])} written, {len(r['unchanged'])} unchanged, "
          f"{len(r['kept'])} kept (differs, no --force)")
    if r["unfilled"]:
        print(f"\n{len(r['unfilled'])} placeholders to fill (each is explained in the table in {GUIDE}):")
        width = max(len(n) for n in r["unfilled"]) + 4
        for name, where in r["unfilled"].items():
            print(f"  {{{{{name}}}}}".ljust(width + 2) + "  " + ", ".join(where))
    else:
        print("\nno unfilled placeholders in the installed templates.")

    if args.hook:
        cmd = values.get("TEST_CMD") or args.test_command
        why = next((src for ph, v, src in rows if ph == "TEST_CMD" and v is None), "")
        if args.no_infer and not cmd:
            why = "--no-infer is set"
        code, msg = write_hook(target, cmd, why)
        print("\n" + msg)
        return code
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
