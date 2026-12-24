# ElevenX integration policy

## Authority and safety

- `main` is the protected source of truth. The integration runner never pushes to or merges into `main`.
- All remote branches are inventoried by full commit SHA before review.
- A branch is not eligible merely because it exists or is ahead of main.
- Only exact branch names in `BRANCH_ALLOWLIST.txt` may be considered for merging.
- `BRANCH_DENYLIST.txt` and the runtime `SKIP` list always take precedence.
- Source refs are rechecked against their pinned SHA immediately before merge.
- Merges use `--no-ff`; conflicts stop execution without automatic resolution.
- No force-push, reset, clean, automatic conflict resolution, or automatic PR merge is permitted.

## Branch classes

- `already_integrated`: source SHA is an ancestor of the pinned main baseline.
- `stale_ancestor`: no unique commits relative to main.
- `review_required`: branch has unique commits and a merge base; manual review and allowlist approval required.
- `unrelated_history`: no merge base; reject pending explicit manual reconciliation.

## Resume and baseline

The integration branch records its initial baseline in `baseline.sha`. A later change to `origin/main` is a hard stop. Rebuild or reconcile in a new controlled branch; never reset the existing integration branch automatically. An interrupted merge/rebase or dirty working tree is also a hard stop.

## Validation

Run `bash scripts/elevenx_verify.sh` after merging. The model-free test suite and package build are separate from model-backed XTTS inference. A skipped/unavailable check is `NOT RUN`, never PASS.

## Push and review

Dry-run is the default. Set `DRY_RUN=0` to perform allowlisted merges. Set `PUSH=1` only after local verification. Push is a normal fast-forward update to this integration branch; no force option is used. Open a pull request to main and require human review plus repository-required CI.
