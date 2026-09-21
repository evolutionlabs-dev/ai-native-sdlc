#!/usr/bin/env bash
# One-liner installer wrapper for the AI-Native SDLC kit.
# Usage: ./install.sh <target-repo> [--force]
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$HERE/install.py" "$@"
