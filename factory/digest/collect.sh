#!/usr/bin/env bash
# Collects the facts for the daily digest as JSON on stdout. Read-only.
# Usage: REPOS="owner/a owner/b" [HOURS=24] collect.sh
set -euo pipefail
: "${REPOS:?}"
since=$(date -u -d "${HOURS:-24} hours ago" +%Y-%m-%dT%H:%M:%SZ)

search() { # query -> [{repo, number, title, summary}]
  gh api -X GET search/issues -f q="$1" -f per_page=50 --jq '[.items[] | {
    repo: (.repository_url | sub(".*/repos/"; "")), number, title,
    summary: ((.body // "") | gsub("<!--[^>]*-->"; "") | gsub("\\s+"; " ") | .[0:400])}]'
}

# The weekly test keeper of a product (docs/design/product-testing-framework.md): its report if it is from this period, or
# the fact that it is overdue. Otherwise nothing. A product without a keeper has no such issues and is left out.
overdue=$(date -u -d "8 days ago" +%Y-%m-%dT%H:%M:%SZ)
keeper() { # repo -> [{repo, number, title, url, seen, total, last_run, overdue}]
  gh api -X GET "repos/$1/issues" -f labels=test-keeper -f state=all -f per_page=10 | jq --arg repo "$1" --arg since "$since" --arg overdue "$overdue" '
    [.[] | select(.pull_request == null)] | sort_by(.created_at) | reverse
    | (map(select(.title | contains("did not run") | not))[0].created_at) as $last
    | .[:1] | map(select(.created_at >= $since or ($last // "") < $overdue)
      | ((.title | capture("(?<seen>[0-9]+) of (?<total>[0-9]+)")) // {seen: null, total: null}) as $n
      | {repo: $repo, number, title, url: .html_url, seen: $n.seen, total: $n.total, last_run: $last, overdue: (($last // "") < $overdue)})'
}

out='{}'
for repo in $REPOS; do
  merged=$(search "repo:$repo is:pr is:merged base:main merged:>=$since")
  decisions=$(search "repo:$repo is:pr is:open base:main label:needs-decision")
  needs=$(search "repo:$repo is:issue is:open label:status:needs-sergey")
  must_read=$(search "repo:$repo is:issue is:open label:status:needs-sergey label:must-read")
  problems_new=$(search "repo:$repo is:issue label:problem created:>=$since")
  problems_closed=$(search "repo:$repo is:issue label:problem closed:>=$since")
  rules=$(search "repo:$repo is:pr is:merged label:rules:changed-without-sergey merged:>=$since" | jq '[.[] | . + {url: "https://github.com/\(.repo)/pull/\(.number)"}]')
  tests=$(keeper "$repo")
  out=$(jq --argjson tk "$tests" --argjson m "$merged" --argjson d "$decisions" --argjson n "$needs" --argjson mr "$must_read" --argjson pn "$problems_new" --argjson pc "$problems_closed" --argjson rc "$rules" '
    .merged += $m | .waiting_for_decision += $d | .waiting_for_sergey += $n | .must_read_unanswered += $mr | .problems_found += $pn | .problems_fixed += $pc | .rules_changed_without_sergey += $rc | .test_keeper += $tk' <<<"$out")
done
jq --arg since "$since" '{since: $since, merged: (.merged // []), waiting_for_decision: (.waiting_for_decision // []),
  waiting_for_sergey: (.waiting_for_sergey // []), must_read_unanswered: (.must_read_unanswered // []),
  problems_found: (.problems_found // []), problems_fixed: (.problems_fixed // []),
  rules_changed_without_sergey: (.rules_changed_without_sergey // []), test_keeper: (.test_keeper // [])}' <<<"$out"
