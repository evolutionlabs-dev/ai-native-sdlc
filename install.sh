#!/usr/bin/env bash
# Copy the kit's core brief, routines and guides into a repository, with a
# starter .sdlc/stop-paths and the digest (.sdlc/digest.py), and optionally
# its modules and a pre-push hook. Idempotent; never overwrites a file you
# changed unless you pass --force; never deletes. On a repository adopted
# with adopt.py, --hook adds only the hook, .sdlc/stop-paths and
# .sdlc/digest.py (adopt.py owns AGENTS.md there).
# Usage: ./install.sh <target-repo> [--with a,b | --all] [--hook] [--no-infer]
#                     [--test-command CMD] [--commands-dir <dir>] [--check] [--force]
#        ./install.sh <target-repo> --codeowners @handle
#        ./install.sh --list-modules
#        ./install.sh --help
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$HERE/install.py" "$@"
