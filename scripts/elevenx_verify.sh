#!/usr/bin/env bash
set -euo pipefail

ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || {
  echo "ERROR: not inside a Git repository" >&2
  exit 2
}
cd "$ROOT"

REMOTE_URL="$(git remote get-url origin)"
case "$REMOTE_URL" in
  *github.com/ljrseals-dev/ElevenX.git|*github.com:ljrseals-dev/ElevenX.git) ;;
  *) echo "ERROR: unexpected origin: $REMOTE_URL" >&2; exit 2 ;;
esac

echo "==> Repository integrity"
git diff --check
python3 -m json.tool integration/integration_manifest.json >/dev/null

echo "==> Branch inventory"
python3 scripts/elevenx_branch_inventory.py --base origin/main

echo "==> Existing project test suite"
if [[ ! -d tests ]] || ! python3 -c 'import pytest' >/dev/null 2>&1; then
  echo "NOT RUN: pytest or tests directory unavailable; refusing acceptance." >&2
  exit 3
fi
python3 -m pytest -q

echo "==> Package build"
if ! python3 -c 'import build' >/dev/null 2>&1; then
  echo "NOT RUN: Python build module unavailable; install build and retry." >&2
  exit 3
fi
python3 -m build

echo "Verification complete. Model-backed XTTS inference is NOT RUN by this model-free gate."
