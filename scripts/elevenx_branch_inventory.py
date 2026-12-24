#!/usr/bin/env python3
"""Inventory origin branches against a pinned main baseline without modifying Git refs."""
from __future__ import annotations
import argparse, json, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

def git(*args: str, check: bool = True) -> str:
    result = subprocess.run(["git", *args], text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if check and result.returncode:
        raise RuntimeError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout.strip()

def is_ancestor(older: str, newer: str) -> bool:
    return subprocess.run(["git", "merge-base", "--is-ancestor", older, newer],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--remote", default="origin")
    parser.add_argument("--output", default="integration/reports/branch-inventory.json")
    args = parser.parse_args()
    git("rev-parse", "--show-toplevel")
    base = git("rev-parse", "--verify", f"{args.base}^{{commit}}")
    refs = git("for-each-ref", "--format=%(refname:short)", f"refs/remotes/{args.remote}").splitlines()
    rows = []
    for ref in sorted(refs):
        name = ref.removeprefix(f"{args.remote}/")
        if name in {"HEAD", "main", "elevenx/integration-01"}: continue
        sha = git("rev-parse", "--verify", f"{ref}^{{commit}}")
        fields = git("show", "-s", "--format=%an%x09%aI%x09%s", sha).split("\t", 2)
        author, authored_at, subject = (fields + ["", "", ""])[:3]
        merge_base = git("merge-base", base, sha, check=False)
        if not merge_base:
            behind = ahead = None
            classification, integrated = "unrelated_history", False
        else:
            counts = git("rev-list", "--left-right", "--count", f"{base}...{sha}").split()
            behind, ahead = int(counts[0]), int(counts[1])
            integrated = is_ancestor(sha, base)
            classification = ("already_integrated" if integrated else
                "stale_ancestor" if ahead == 0 else "review_required")
        rows.append({"branch":name,"ref":ref,"sha":sha,"author":author,
            "authored_at":authored_at,"subject":subject,"merge_base_sha":merge_base or None,
            "ahead_of_main":ahead,"behind_main":behind,"already_integrated":integrated,
            "classification":classification,"eligible":False,
            "eligibility_reason":"Explicit allowlist approval and clean merge validation required."})
    report={"repository":"ljrseals-dev/ElevenX","baseline_ref":args.base,"baseline_sha":base,
        "generated_at":datetime.now(timezone.utc).isoformat(),
        "remote_branch_count_excluding_main_and_head":len(rows),"branches":rows}
    output=Path(args.output); output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"baseline_sha":base,"branches":len(rows),
        "review_required":sum(r["classification"]=="review_required" for r in rows),
        "already_integrated":sum(r["already_integrated"] for r in rows),
        "stale_ancestors":sum(r["classification"]=="stale_ancestor" for r in rows),
        "unrelated_history":sum(r["classification"]=="unrelated_history" for r in rows),
        "output":str(output)},indent=2))
    return 0

if __name__=="__main__":
    try: raise SystemExit(main())
    except Exception as exc:
        print(f"inventory error: {exc}",file=sys.stderr); raise SystemExit(2)
