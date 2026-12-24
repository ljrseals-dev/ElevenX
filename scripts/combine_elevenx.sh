#!/usr/bin/env bash
# Evidence-driven integration. No branch is merged unless explicitly allowlisted.
# Dry-run: DRY_RUN=1 bash scripts/combine_elevenx.sh
# Apply:    DRY_RUN=0 PUSH=0 bash scripts/combine_elevenx.sh
# Push:     DRY_RUN=0 PUSH=1 bash scripts/combine_elevenx.sh
set -euo pipefail

REPO_SLUG="ljrseals-dev/ElevenX"
TARGET="elevenx/integration-01"
BASE_REF="origin/main"
REMOTE="origin"
DRY_RUN="${DRY_RUN:-1}"
PUSH="${PUSH:-0}"
ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || { echo "ERROR: run inside a Git repository" >&2; exit 2; }
cd "$ROOT"

URL="$(git remote get-url "$REMOTE")"
case "$URL" in
  *github.com/ljrseals-dev/ElevenX.git|*github.com:ljrseals-dev/ElevenX.git) ;;
  *) echo "ERROR: expected $REPO_SLUG; found $URL" >&2; exit 2 ;;
esac
[[ -z "$(git status --porcelain)" ]] || { echo "ERROR: dirty working tree; commit or stash first." >&2; exit 2; }
[[ ! -f "$(git rev-parse --git-path MERGE_HEAD)" ]] || { echo "ERROR: unfinished merge." >&2; exit 2; }
[[ ! -d "$(git rev-parse --git-path rebase-merge)" && ! -d "$(git rev-parse --git-path rebase-apply)" ]] || { echo "ERROR: unfinished rebase." >&2; exit 2; }

git fetch --prune "$REMOTE"
BASE_SHA="$(git rev-parse --verify "${BASE_REF}^{commit}")"

if git show-ref --verify --quiet "refs/heads/$TARGET"; then
  git switch "$TARGET"
elif git show-ref --verify --quiet "refs/remotes/$REMOTE/$TARGET"; then
  git switch --track -c "$TARGET" "$REMOTE/$TARGET"
else
  if [[ "$DRY_RUN" == "1" ]]; then
    python3 scripts/elevenx_branch_inventory.py --base "$BASE_SHA" --output /tmp/elevenx-branch-inventory.json
    echo "DRY RUN: target branch does not exist; no branch or commit created."
    exit 0
  fi
  git switch -c "$TARGET" "$BASE_SHA"
  mkdir -p integration/logs integration/reports
  printf '%s\\n' "$BASE_SHA" > integration/baseline.sha
  git add integration/baseline.sha
  git -c user.name="ElevenX Integration Bot" -c user.email="automation@users.noreply.github.com" commit -m "chore(integration): record ElevenX baseline"
fi

[[ -f integration/baseline.sha ]] || { echo "ERROR: integration baseline marker missing; manual reconciliation required." >&2; exit 2; }
RECORDED_BASE="$(cat integration/baseline.sha)"
[[ "$RECORDED_BASE" == "$BASE_SHA" ]] || {
  echo "ERROR: baseline changed (recorded $RECORDED_BASE, current $BASE_SHA)." >&2
  echo "Create a controlled rebuild; do not reset or rebase automatically." >&2; exit 2;
}

if [[ "$DRY_RUN" == "1" ]]; then
  python3 scripts/elevenx_branch_inventory.py --base "$BASE_SHA" --output /tmp/elevenx-branch-inventory.json
else
  python3 scripts/elevenx_branch_inventory.py --base "$BASE_SHA"
fi
LEDGER="integration/logs/merge-ledger.tsv"
if [[ "$DRY_RUN" != "1" ]]; then
  mkdir -p "$(dirname "$LEDGER")"
  touch "$LEDGER"
fi

contains_line() { grep -Fqx -- "$1" "$2" 2>/dev/null; }
is_skipped() {
  local item="$1" word
  for word in ${SKIP:-}; do [[ "$word" == "$item" ]] && return 0; done
  return 1
}
is_allowed() {
  local item="$1" word
  contains_line "$item" integration/BRANCH_ALLOWLIST.txt && return 0
  for word in ${ALLOWLIST:-}; do [[ "$word" == "$item" ]] && return 0; done
  return 1
}

while IFS= read -r ref; do
  name="${ref#refs/remotes/$REMOTE/}"
  [[ "$name" == "HEAD" || "$name" == "main" || "$name" == "$TARGET" ]] && continue
  if contains_line "$name" integration/BRANCH_DENYLIST.txt || is_skipped "$name"; then
    echo "SKIPPED $name (denylist/SKIP)"; continue
  fi
  if ! is_allowed "$name"; then
    echo "HELD $name (not explicitly allowlisted)"; continue
  fi

  PINNED_SHA="$(git rev-parse --verify "${ref}^{commit}")"
  CURRENT_REMOTE_SHA="$(git ls-remote "$REMOTE" "refs/heads/$name" | awk '{print $1}')"
  [[ "$CURRENT_REMOTE_SHA" == "$PINNED_SHA" ]] || { echo "ERROR: $name changed after inventory." >&2; exit 2; }
  git merge-base "$BASE_SHA" "$PINNED_SHA" >/dev/null 2>&1 || { echo "ERROR: unrelated history in $name." >&2; exit 2; }
  if git merge-base --is-ancestor "$PINNED_SHA" HEAD; then echo "ALREADY INCLUDED $name $PINNED_SHA"; continue; fi

  echo "==> Candidate $name @ $PINNED_SHA"
  if [[ "$DRY_RUN" == "1" ]]; then echo "DRY RUN: would merge $name"; continue; fi
  if git merge --no-ff --no-edit "$PINNED_SHA"; then
    printf '%s\t%s\t%s\n' "$name" "$PINNED_SHA" "$(git rev-parse HEAD)" >> "$LEDGER"
  else
    echo "CONFLICT: $name. Resolve manually, commit the merge, then rerun." >&2; exit 1
  fi
done < <(git for-each-ref --format='%(refname)' "refs/remotes/$REMOTE" | sort)

if [[ "$DRY_RUN" == "1" ]]; then echo "DRY RUN complete; no merges or pushes performed."; exit 0; fi
bash scripts/elevenx_verify.sh
CURRENT_BASE_SHA="$(git rev-parse --verify "${BASE_REF}^{commit}")"
[[ "$CURRENT_BASE_SHA" == "$BASE_SHA" ]] || {
  echo "ERROR: origin/main moved during integration; do not push this branch." >&2; exit 2;
}
git add integration
if ! git diff --cached --quiet; then
  git -c user.name="ElevenX Integration Bot" -c user.email="automation@users.noreply.github.com" commit -m "chore(integration): record branch merge ledger and verification evidence"
fi
if [[ "$PUSH" == "1" ]]; then
  git push "$REMOTE" "HEAD:refs/heads/$TARGET"
  echo "PUSHED $TARGET. Open a pull request for human review; main is never merged by this script."
else
  echo "NOT PUSHED: set PUSH=1 only after reviewing verification output."
fi
