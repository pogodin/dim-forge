#!/usr/bin/env bash
# Collects the facts for the daily digest as JSON on stdout. Read-only.
# Usage: REPOS="owner/a owner/b" [HOURS=24] collect.sh
set -euo pipefail
shopt -s inherit_errexit   # a refused call inside $( ) stops the run too
: "${REPOS:?}"
since=$(date -u -d "${HOURS:-24} hours ago" +%Y-%m-%dT%H:%M:%SZ)

# Plain lists, never the search API: with a token that may not read pull requests, search answers "0 found" without an
# error, and the digest then reports a quiet day (23 December 2026). A list call that is refused stops the run instead.
facts='{repo: $repo, number, title, summary: ((.body // "") | gsub("<!--[^>]*-->"; "") | gsub("\\s+"; " ") | .[0:400])}'
list() { # path, then -f key=value... -> every item, up to 300
  local path="$1" page out='[]' part; shift
  for page in 1 2 3; do
    part=$(gh api -X GET "$path" "$@" -f per_page=100 -f page=$page)
    out=$(jq -s '.[0] + .[1]' <(echo "$out") <(echo "$part"))
    [ "$(jq length <<<"$part")" = 100 ] || break
  done
  echo "$out"
}
pick() { # repo, jq condition on one item -> [{repo, number, title, summary}]
  jq --arg repo "$1" --arg since "$since" "[.[] | select($2) | $facts]"
}

# The weekly test keeper of a product (docs/design/product-testing-framework.md): its report if it is from this period, or
# the fact that it is overdue. Otherwise nothing. A product without a keeper has no such issues and is left out.
overdue=$(date -u -d "8 days ago" +%Y-%m-%dT%H:%M:%SZ)
keeper() { # repo -> [{repo, number, title, url, seen, total, tests_pr, last_run, overdue}]
  gh api -X GET "repos/$1/issues" -f labels=test-keeper -f state=all -f per_page=10 | jq --arg repo "$1" --arg since "$since" --arg overdue "$overdue" '
    [.[] | select(.pull_request == null)] | sort_by(.created_at) | reverse
    | (map(select(.title | contains("did not run") | not))[0].created_at) as $last
    | .[:1] | map(select(.created_at >= $since or ($last // "") < $overdue)
      | ((.title | capture("(?<seen>[0-9]+) of (?<total>[0-9]+)")) // {seen: null, total: null}) as $n
      | {repo: $repo, number, title, url: .html_url, seen: $n.seen, total: $n.total,
         tests_pr: ((.body // "") | (capture("New tests: (?<pr>https://[^ \r\n]+)") // {pr: null}).pr), last_run: $last, overdue: (($last // "") < $overdue)})'
}

# The project status page is written by hand (factory/status.json). When it was last touched, so that the loop below
# can count what merged after that: several days old with merges since means the page no longer says what is true.
status_file="${STATUS_FILE:-factory/status.json}"
status_updated=$( [ -f "$status_file" ] && jq -r '.updated // empty' "$status_file" || true )

schedules="$(dirname "${BASH_SOURCE[0]}")/../scripts/schedules.py"   # what did not start in time: factory/schedules.md

out='{}'
for repo in $REPOS; do
  closed=$(list "repos/$repo/pulls" -f state=closed -f base=main -f sort=updated -f direction=desc)
  open=$(list "repos/$repo/pulls" -f state=open -f base=main)
  asks=$(list "repos/$repo/issues" -f state=open -f labels=status:needs-sergey)
  problems=$(list "repos/$repo/issues" -f state=all -f labels=problem -f since="$since")
  landed='(.merged_at // "") >= $since'
  issue='.pull_request == null'
  merged=$(pick "$repo" "$landed" <<<"$closed")
  decisions=$(pick "$repo" 'any(.labels[]; .name == "needs-decision")' <<<"$open")
  needs=$(pick "$repo" "$issue" <<<"$asks")
  must_read=$(pick "$repo" "$issue and any(.labels[]; .name == \"must-read\")" <<<"$asks")
  problems_new=$(pick "$repo" "$issue and .created_at >= \$since" <<<"$problems")
  problems_closed=$(pick "$repo" "$issue and (.closed_at // \"\") >= \$since" <<<"$problems")
  rules=$(pick "$repo" "$landed and any(.labels[]; .name == \"rules:changed-without-sergey\")" <<<"$closed" | jq '[.[] | . + {url: "https://github.com/\(.repo)/pull/\(.number)"}]')
  by_rules=$(pick "$repo" "$landed and any(.labels[]; .name == \"merged:by-the-rules\")" <<<"$closed" | jq '[.[] | . + {url: "https://github.com/\(.repo)/pull/\(.number)"}]')
  tests=$(keeper "$repo")
  late=$(python3 "$schedules" "$repo")
  after_status=$([ -n "$status_updated" ] && jq --arg u "$status_updated" '[.[] | select((.merged_at // "") > $u)] | length' <<<"$closed" || echo 0)
  out=$(jq --argjson tk "$tests" --argjson sch "$late" --argjson as "$after_status" --argjson m "$merged" --argjson d "$decisions" --argjson n "$needs" --argjson mr "$must_read" --argjson pn "$problems_new" --argjson pc "$problems_closed" --argjson rc "$rules" --argjson br "$by_rules" '
    .merged += $m | .waiting_for_decision += $d | .waiting_for_sergey += $n | .must_read_unanswered += $mr | .problems_found += $pn | .problems_fixed += $pc | .rules_changed_without_sergey += $rc | .merged_by_the_rules += $br | .test_keeper += $tk | .schedules += $sch | .merged_after_status += $as' <<<"$out")
done
jq --arg since "$since" --arg updated "$status_updated" '(if $updated == "" then null else (((now - ($updated | fromdateiso8601)) / 86400) | floor) as $days
  | {updated: $updated, days_old: $days, merged_since: (.merged_after_status // 0), stale: ($days >= 3 and (.merged_after_status // 0) > 0)} end) as $status
  | {since: $since, status_page: $status, merged: (.merged // []), waiting_for_decision: (.waiting_for_decision // []),
  waiting_for_sergey: (.waiting_for_sergey // []), must_read_unanswered: (.must_read_unanswered // []),
  problems_found: (.problems_found // []), problems_fixed: (.problems_fixed // []),
  rules_changed_without_sergey: (.rules_changed_without_sergey // []), merged_by_the_rules: (.merged_by_the_rules // []), test_keeper: (.test_keeper // []),
  schedules: (.schedules // [])}' <<<"$out"
