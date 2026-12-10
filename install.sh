#!/usr/bin/env bash
# Copy the kit's prose templates into a repository. Idempotent; never
# overwrites a file you changed unless you pass --force.
# Usage: ./install.sh <target-repo> [--force]
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$HERE/install.py" "$@"
