#!/usr/bin/env bash
# Create or update the factory labels in a repo. Usage: sync-labels.sh owner/repo
set -euo pipefail
repo="$1"
dir="$(cd "$(dirname "$0")/.." && pwd)"
grep -E '^- \{' "$dir/labels.yaml" | while IFS= read -r line; do
  name=$(sed -E 's/.*name: "([^"]+)".*/\1/' <<<"$line")
  color=$(sed -E 's/.*color: "([^"]+)".*/\1/' <<<"$line")
  desc=$(sed -E 's/.*description: "([^"]+)".*/\1/' <<<"$line")
  was=$(sed -nE 's/.*was: "([^"]+)".*/\1/p' <<<"$line")
  enc=$(jq -rn --arg n "$name" '$n|@uri')
  if [ -n "$was" ]; then
    old=$(jq -rn --arg n "$was" '$n|@uri')
    if gh api "repos/$repo/labels/$old" >/dev/null 2>&1; then
      if gh api "repos/$repo/labels/$enc" >/dev/null 2>&1; then
        # Both exist, so GitHub refuses to rename: move the label issue by issue, then drop the old one.
        while n=$(gh api "repos/$repo/issues?labels=$old&state=all&per_page=1" --jq '.[0].number // empty') && [ -n "$n" ]; do
          gh api -X POST "repos/$repo/issues/$n/labels" -f "labels[]=$name" >/dev/null
          gh api -X DELETE "repos/$repo/issues/$n/labels/$old" >/dev/null
        done
        gh api -X DELETE "repos/$repo/labels/$old" >/dev/null
      else
        gh api -X PATCH "repos/$repo/labels/$old" -f new_name="$name" >/dev/null
      fi
      echo "was $was"
    fi
  fi
  if gh api "repos/$repo/labels/$enc" >/dev/null 2>&1; then
    gh api -X PATCH "repos/$repo/labels/$enc" -f color="$color" -f description="$desc" >/dev/null
  else
    gh api -X POST "repos/$repo/labels" -f name="$name" -f color="$color" -f description="$desc" >/dev/null
  fi
  echo "ok  $name"
done
