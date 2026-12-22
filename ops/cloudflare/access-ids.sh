#!/usr/bin/env bash
# Prints ACCESS_TEAM_DOMAIN and ACCESS_AUD of the dashboard's Access application as NAME=value lines. Read-only.
# The dashboard checks every request against them (dashboard/server/access.ts). Neither is a secret.
# Env: CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID.
set -euo pipefail
get() {
  curl -sS --fail-with-body "https://api.cloudflare.com/client/v4/accounts/$CLOUDFLARE_ACCOUNT_ID/access/$1" \
    -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN"
}
team=$(get organizations | jq -er .result.auth_domain)
aud=$(get 'apps?per_page=100' | jq -er 'first(.result[] | select(.name == "dim-forge dashboard") | .aud)')
printf 'ACCESS_TEAM_DOMAIN=%s\nACCESS_AUD=%s\n' "$team" "$aud"
