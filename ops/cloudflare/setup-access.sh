#!/usr/bin/env bash
# Idempotent: one-time PIN login + reusable "only owner" policy + Access app covering
# <project>.pages.dev and all preview URLs. Env: CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID, PAGES_PROJECT, ALLOWED_EMAIL.
set -euo pipefail
API="https://api.cloudflare.com/client/v4/accounts/$CLOUDFLARE_ACCOUNT_ID/access"
cf() { # method path [json]
  local out; out=$(curl -sS -X "$1" "$API$2" -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
    -H "Content-Type: application/json" ${3:+--data "$3"})
  if [ "$(jq -r .success <<<"$out")" != "true" ]; then echo "::error::$1 $2 failed: $(jq -c .errors <<<"$out")" >&2; exit 1; fi
  echo "$out"
}
DOMAIN="$PAGES_PROJECT.pages.dev"

# 1. Login method: one-time PIN sent to the allowed email.
IDP=$(cf GET /identity_providers | jq -r '.result[] | select(.type=="onetimepin") | .id' | head -1)
[ -n "$IDP" ] || IDP=$(cf POST /identity_providers '{"name":"One-time PIN","type":"onetimepin","config":{}}' | jq -r .result.id)
echo "IdP: $IDP"

# 2. Reusable policy: allow only the owner's email.
POLICY_BODY=$(jq -nc --arg e "$ALLOWED_EMAIL" '{name:"dim-forge owner only",decision:"allow",include:[{email:{email:$e}}],session_duration:"720h"}')
POL=$(cf GET /policies | jq -r '.result[] | select(.name=="dim-forge owner only") | .id' | head -1)
if [ -n "$POL" ]; then cf PUT "/policies/$POL" "$POLICY_BODY" >/dev/null; else POL=$(cf POST /policies "$POLICY_BODY" | jq -r .result.id); fi
echo "Policy: $POL"

# 3. Access application for production and preview URLs.
APP_BODY=$(jq -nc --arg d "$DOMAIN" --arg p "$POL" --arg i "$IDP" '{
  name:"dim-forge dashboard", type:"self_hosted", domain:$d,
  destinations:[{type:"public",uri:$d},{type:"public",uri:("*."+$d)}],
  session_duration:"720h", allowed_idps:[$i], auto_redirect_to_identity:true,
  policies:[{id:$p,precedence:1}] }')
APP=$(cf GET /apps | jq -r '.result[] | select(.name=="dim-forge dashboard") | .id' | head -1)
if [ -n "$APP" ]; then cf PUT "/apps/$APP" "$APP_BODY" >/dev/null; else APP=$(cf POST /apps "$APP_BODY" | jq -r .result.id); fi
echo "App: $APP — https://$DOMAIN is now behind Cloudflare Access"
