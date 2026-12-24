#!/usr/bin/env bash
set -euo pipefail
ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || { echo "ERROR: not in a Git repository" >&2; exit 2; }
cd "$ROOT"
git fetch --prune origin
exec python3 scripts/elevenx_branch_inventory.py "$@"
