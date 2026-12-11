#!/usr/bin/env bash
# Copy the kit's core brief, routines and guides into a repository, with a
# starter .sdlc/stop-paths and the digest (.sdlc/digest.py), and optionally
# its modules, a pre-push hook (--hook) and the pull-request gate (--ci:
# .github/workflows/sdlc-gate.yml and .sdlc/pr_gate.py). Idempotent; never
# overwrites a file you changed unless you pass --force; never deletes. On a
# repository adopted with adopt.py, --hook and --ci add only the gate,
# .sdlc/stop-paths and .sdlc/digest.py (adopt.py owns AGENTS.md there).
# Usage: ./install.sh --demo [--keep]     (a throwaway demo; touches no repo of yours)
#        ./install.sh <target-repo> [--with a,b | --all] [--hook] [--ci] [--no-infer]
#                     [--test-command CMD] [--set NAME=VALUE] [--commands-dir <dir>]
#                     [--commit [--approver NAME]] [--check] [--force]
#        ./install.sh <target-repo> --codeowners @handle
#        ./install.sh --list-modules
#        ./install.sh --help
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$HERE/install.py" "$@"
