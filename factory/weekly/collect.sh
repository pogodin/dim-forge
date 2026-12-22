#!/usr/bin/env bash
# Collects the facts and metrics for the weekly review as JSON on stdout. Read-only.
# Usage: REPOS="owner/a owner/b" [DAYS=7] collect.sh
set -euo pipefail
: "${REPOS:?}"
days="${DAYS:-7}"
since=$(date -u -d "$days days ago" +%Y-%m-%dT%H:%M:%SZ)

search() { # query -> [{repo, number, title, summary, created_at, closed_at, labels}]
  gh api -X GET search/issues -f q="$1" -f per_page=100 --jq '[.items[] | {
    repo: (.repository_url | sub(".*/repos/"; "")), number, title,
    summary: ((.body // "") | gsub("<!--[^>]*-->"; "") | gsub("\\s+"; " ") | .[0:300]),
    created_at, closed_at, labels: [.labels[].name]}]'
}

out='{}'
for repo in $REPOS; do
  out=$(jq \
    --argjson merged "$(search "repo:$repo is:pr is:merged base:main merged:>=$since")" \
    --argjson waiting "$(search "repo:$repo is:pr is:open base:main label:needs-decision")" \
    --argjson needs "$(search "repo:$repo is:issue is:open label:status:needs-sergey")" \
    --argjson pnew "$(search "repo:$repo is:issue label:problem created:>=$since")" \
    --argjson pclosed "$(search "repo:$repo is:issue label:problem closed:>=$since")" \
    --argjson popen "$(search "repo:$repo is:issue is:open label:problem")" \
    --argjson ideas "$(search "repo:$repo is:issue is:open label:idea")" \
    --argjson kaizen "$(search "repo:$repo is:issue is:open label:kaizen")" '
    .merged += $merged | .waiting_for_decision += $waiting | .waiting_for_sergey += $needs
    | .problems_found += $pnew | .problems_fixed += $pclosed | .problems_open += $popen
    | .ideas += $ideas | .kaizen_open += $kaizen' <<<"$out")
done

# Metrics are computed here, by arithmetic, never by the model.
jq --arg since "$since" --argjson days "$days" '
  def hours: (.closed_at | fromdateiso8601) - (.created_at | fromdateiso8601) | . / 3600;
  def median: sort | if length == 0 then null elif length % 2 == 1 then .[length / 2 | floor] else (.[length / 2 - 1] + .[length / 2]) / 2 end;
  (.merged // []) as $m
  | {since: $since, days: $days,
     metrics: {
       merged_prs: ($m | length),
       merged_by_repo: ($m | group_by(.repo) | map({key: .[0].repo, value: length}) | from_entries),
       median_hours_open_to_merge: ($m | map(hours) | median | if . then (. * 10 | round / 10) else null end),
       waiting_for_decision: (.waiting_for_decision // [] | length),
       waiting_for_sergey: (.waiting_for_sergey // [] | length),
       problems_found: (.problems_found // [] | length),
       problems_fixed: (.problems_fixed // [] | length),
       problems_open: (.problems_open // [] | length),
       escaped_defects: ([(.problems_found // [])[] | select(.labels | index("problem:product-bug"))] | length),
       factory_gaps: ([(.problems_found // [])[] | select(.labels | index("problem:factory-gap"))] | length),
       open_ideas: (.ideas // [] | length),
       open_kaizen: (.kaizen_open // [] | length)},
     merged: ($m | map({repo, number, title})),
     problems_found: (.problems_found // [] | map({repo, number, title, labels})),
     problems_open: (.problems_open // [] | map({repo, number, title, labels})),
     ideas: (.ideas // [] | map({repo, number, title, summary})),
     kaizen_open: (.kaizen_open // [] | map({repo, number, title})),
     waiting_for_decision: (.waiting_for_decision // [] | map({repo, number, title})),
     waiting_for_sergey: (.waiting_for_sergey // [] | map({repo, number, title}))}' <<<"$out"
