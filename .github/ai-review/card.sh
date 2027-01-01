#!/usr/bin/env bash
# the developer decides from the card alone, so a card has every field of their template (factory/attention.md): problem, solution,
# benefits, trade-offs, numbered alternatives and a recommendation, in English and in Russian. When a rule asks them about
# a change that the reviewer itself would approve, the reviewer can leave them out (gym-tracker#157, sent back by them).
# So ai-review.yml checks it, asks once more for the missing fields only, and act.sh shows no card without them.
# Usage: card.sh fields      Env: RESULT. Prints the fields its decision lacks.
#        card.sh complete    Env: RESULT (the reviewer's JSON), DECISION_FILE (what the rules say), SCREENS_CHANGED, ROUNDS,
#                            MAX_REVIEW_ROUNDS, EXTRA (JSON with the fields from the second question, if it was asked).
#                            Outputs: result (RESULT with the fields from EXTRA added), missing (the fields still empty).
set -euo pipefail
LIB='
  ["title", "problem", "solution", "benefits", "tradeoffs", "alternatives", "recommendation"] as $names
  | [$names[] | ., . + "_ru"] as $fields
  | def ok($d; $f): ($d[$f] // "" | if type == "string" then . else "" end)
      | if $f | startswith("alternatives") then test("^\\s*1[.)]\\s*\\S") else test("\\S") end;
  '
fields() { jq -r "$LIB"' (.decision // {}) as $d | [$fields[] | select(ok($d; .) | not)] | join(" ")'; }

case "${1:?usage: card.sh fields | complete}" in
  fields) fields <<<"$RESULT" ;;
  complete)
    out="${GITHUB_OUTPUT:-/dev/stdout}"
    [ -n "${RESULT:-}" ] || { echo "No review to check."; exit 0; }
    # Which reviews end as a card: act.sh decides it by the same facts.
    last=false; [ "${ROUNDS:-0}" -lt "${MAX_REVIEW_ROUNDS:-3}" ] || last=true
    card=$(jq -r --argjson last "$last" --arg screens "${SCREENS_CHANGED:-0}" --slurpfile rules "${DECISION_FILE:?}" '
      .answers as $said | $rules[0] as $r
      | if .missing_pictures == true then false
        elif .verdict == "changes" then $last
        else .verdict == "escalate" or ($r.force_reason // "") != "" or ($screens | IN("", "0") | not)
          or any($r.questions[]?; .rule as $rule | [$said[]? | select(.rule == $rule) | .answer] | length == 0 or any(.[]; . != "yes"))
        end' <<<"$RESULT")
    [ "$card" = true ] || { echo "No card, no fields needed."; exit 0; }
    result=$(jq -c --argjson extra "${EXTRA:-null}" "$LIB"'
      (.decision // {}) as $d | ($extra.decision // {}) as $e
      | .decision = $d + ([$fields[] | select((ok($d; .) | not) and ok($e; .)) | {(.): $e[.]}] | add // {})' <<<"$RESULT")
    missing=$(fields <<<"$result")
    echo "result=$result" >> "$out"
    echo "missing=$missing" >> "$out"
    echo "${missing:+The card lacks: }${missing:-The card has every field.}"
    ;;
  *) echo "usage: card.sh fields | complete" >&2; exit 2 ;;
esac
