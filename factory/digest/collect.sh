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

out='{}'
for repo in $REPOS; do
  merged=$(search "repo:$repo is:pr is:merged base:main merged:>=$since")
  decisions=$(search "repo:$repo is:pr is:open base:main label:needs-decision")
  needs=$(search "repo:$repo is:issue is:open label:status:needs-sergey")
  must_read=$(search "repo:$repo is:issue is:open label:status:needs-sergey label:must-read")
  problems_new=$(search "repo:$repo is:issue label:problem created:>=$since")
  problems_closed=$(search "repo:$repo is:issue label:problem closed:>=$since")
  rules=$(search "repo:$repo is:pr is:merged label:rules:changed-without-sergey merged:>=$since" | jq '[.[] | . + {url: "https://github.com/\(.repo)/pull/\(.number)"}]')
  out=$(jq --argjson m "$merged" --argjson d "$decisions" --argjson n "$needs" --argjson mr "$must_read" --argjson pn "$problems_new" --argjson pc "$problems_closed" --argjson rc "$rules" '
    .merged += $m | .waiting_for_decision += $d | .waiting_for_sergey += $n | .must_read_unanswered += $mr | .problems_found += $pn | .problems_fixed += $pc | .rules_changed_without_sergey += $rc' <<<"$out")
done
jq --arg since "$since" '{since: $since, merged: (.merged // []), waiting_for_decision: (.waiting_for_decision // []),
  waiting_for_sergey: (.waiting_for_sergey // []), must_read_unanswered: (.must_read_unanswered // []),
  problems_found: (.problems_found // []), problems_fixed: (.problems_fixed // []),
  rules_changed_without_sergey: (.rules_changed_without_sergey // [])}' <<<"$out"
