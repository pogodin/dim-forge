#!/usr/bin/env bash
# Collects the facts and metrics for the weekly review as JSON on stdout. Read-only.
# Usage: REPOS="owner/a owner/b" [DAYS=7] collect.sh
set -euo pipefail
shopt -s inherit_errexit   # a refused call inside $( ) stops the run too
: "${REPOS:?}"
days="${DAYS:-7}"
since=$(date -u -d "$days days ago" +%Y-%m-%dT%H:%M:%SZ)

# Plain lists, never the search API, for the reason given in factory/digest/collect.sh: search hides what the token may not
# read and answers "0 found". A list call that is refused stops the run instead.
list() { # path, then -f key=value... -> every item; a list sorted by update time stops at the start of the period
  local path="$1" page=1 out='[]' part; shift
  while :; do
    part=$(gh api -X GET "$path" "$@" -f per_page=100 -f page=$page)
    out=$(jq -s '.[0] + .[1]' <(echo "$out") <(echo "$part"))
    [ "$(jq length <<<"$part")" = 100 ] || break
    if [[ " $* " == *" sort=updated "* ]] && jq -e --arg since "$since" '.[-1].updated_at < $since' <<<"$part" >/dev/null; then break; fi
    page=$((page + 1))
  done
  echo "$out"
}
pick() { # repo, jq condition on one item -> [{repo, number, title, summary, created_at, closed_at, labels}]
  jq --arg repo "$1" --arg since "$since" "[.[] | select($2) | {repo: \$repo, number, title,
    summary: ((.body // \"\") | gsub(\"<!--[^>]*-->\"; \"\") | gsub(\"\\\\s+\"; \" \") | .[0:300]),
    created_at, closed_at, labels: [.labels[].name]}]"
}

ledger="$(dirname "${BASH_SOURCE[0]}")/../scripts/defects.py"   # who found each defect: factory/problems.md
out='{}'
issue='.pull_request == null'
for repo in $REPOS; do
  # The workflow token may not list pull requests of a private repository, so those are left out and the facts say so.
  private=$(gh api -X GET "repos/$repo" | jq .private)
  closed='[]' open='[]' unread='[]'
  if [ "$private" = false ]; then
    closed=$(list "repos/$repo/pulls" -f state=closed -f base=main -f sort=updated -f direction=desc)
    open=$(list "repos/$repo/pulls" -f state=open -f base=main)
  else
    unread=$(jq -n --arg repo "$repo" '[$repo]')
  fi
  problems=$(list "repos/$repo/issues" -f state=all -f labels=problem)
  needs=$(list "repos/$repo/issues" -f state=open -f labels=status:needs-sergey | pick "$repo" "$issue")
  ideas=$(list "repos/$repo/issues" -f state=open -f labels=idea | pick "$repo" "$issue")
  kaizen=$(list "repos/$repo/issues" -f state=open -f labels=kaizen | pick "$repo" "$issue")
  merged=$(pick "$repo" '(.merged_at // "") >= $since' <<<"$closed")
  waiting=$(pick "$repo" 'any(.labels[]; .name == "needs-decision")' <<<"$open")
  pnew=$(pick "$repo" "$issue and .created_at >= \$since" <<<"$problems")
  pclosed=$(pick "$repo" "$issue and (.closed_at // \"\") >= \$since" <<<"$problems")
  by=$(jq --arg since "$since" '[.[] | select(.pull_request == null and .created_at >= $since) | select(any(.labels[]; .name == "test-keeper" or .name == "proof-map" or .name == "mutation") | not)]' <<<"$problems" | python3 "$ledger" count)
  score=$(list "repos/$repo/issues" -f state=all -f labels=mutation | jq --arg repo "$repo" --arg since "$since" '[.[] | select(.pull_request == null and .created_at >= $since)] | sort_by(.created_at) | reverse | .[:1]
    | map({repo: $repo} + ((.title | capture("(?<percent>[0-9.]+)% \\((?<noticed>[0-9]+) of (?<total>[0-9]+)\\), floor (?<floor>[0-9.]+)%") | map_values(tonumber)) // {did_not_run: true}))')
  popen=$(pick "$repo" "$issue and .state == \"open\"" <<<"$problems")
  out=$(jq --argjson by "$by" --argjson score "$score" --argjson unread "$unread" --slurpfile merged <(echo "$merged") --argjson waiting "$waiting" --argjson needs "$needs" \
    --argjson pnew "$pnew" --argjson pclosed "$pclosed" --argjson popen "$popen" --argjson ideas "$ideas" --argjson kaizen "$kaizen" '
    .by += [$by] | .score += $score | .merged += $merged[0] | .waiting_for_decision += $waiting | .waiting_for_sergey += $needs
    | .problems_found += $pnew | .problems_fixed += $pclosed | .problems_open += $popen
    | .ideas += $ideas | .kaizen_open += $kaizen | .pull_requests_not_read += $unread' <<<"$out")
done

# Metrics are computed here, by arithmetic, never by the model.
jq --arg since "$since" --argjson days "$days" '
  def hours: (.closed_at | fromdateiso8601) - (.created_at | fromdateiso8601) | . / 3600;
  def median: sort | if length == 0 then null elif length % 2 == 1 then .[length / 2 | floor] else (.[length / 2 - 1] + .[length / 2]) / 2 end;
  (.merged // []) as $m
  | {since: $since, days: $days,
     pull_requests_not_read: (.pull_requests_not_read // []),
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
       defects_by_finder: (reduce ((.by // [])[] | to_entries[]) as $e ({}; .[$e.key] += $e.value)),
       mutation_score: (.score // []),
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
