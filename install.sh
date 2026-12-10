#!/usr/bin/env bash
# Copy the kit's prose templates and guides into a repository. Idempotent;
# never overwrites a file you changed unless you pass --force; never deletes.
# Usage: ./install.sh <target-repo> [--commands-dir <dir>] [--force]
#        ./install.sh --help
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$HERE/install.py" "$@"
