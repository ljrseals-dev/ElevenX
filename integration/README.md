# ElevenX integration workspace

This workspace consolidates remote branch evidence and governs any proposed merge into `elevenx/integration-01`.

## Operator sequence

1. Clone the repository and confirm the working tree is clean.
2. Run `bash scripts/elevenx_branch_inventory.sh`.
3. Review `integration/reports/branch-inventory.json` and inspect candidate diffs.
4. Add only approved exact branch names to `BRANCH_ALLOWLIST.txt`.
5. Add exclusions to `BRANCH_DENYLIST.txt`.
6. Run the default dry-run: `bash scripts/combine_elevenx.sh`.
7. After review, apply: `DRY_RUN=0 PUSH=0 bash scripts/combine_elevenx.sh`.
8. Run `bash scripts/elevenx_verify.sh` and preserve the complete output.
9. Only after acceptance, push with `DRY_RUN=0 PUSH=1 bash scripts/combine_elevenx.sh`.
10. Open a PR to `main`; do not auto-merge.

The initial allowlist is intentionally empty. Branches with independent or divergent histories must not be bulk-merged. The current repository has stacked feature PRs and multiple overlapping implementations; review each stack as a unit.
