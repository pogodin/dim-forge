<!-- spec: covers=ops/cloudflare/**,.github/workflows/setup-access.yml,.github/workflows/deploy-dashboard.yml -->
# Cloudflare setup

Hosting per [decision 0003](../../docs/decisions/0003-hosting-platform-proposed.md). Account ID: `339083714f495cd22be859989f67bc22` (not a secret).

## What runs where

| What | How |
|---|---|
| Dashboard site | Cloudflare Pages project `dim-forge-dashboard`, published by `.github/workflows/deploy-dashboard.yml` on every merge to `main` that touches `dashboard/`, `docs/design/`, `factory/status.json` or `factory/decision/people.json` (or run it by hand) |
| Privacy | Cloudflare Access app "dim-forge dashboard" covering `dim-forge-dashboard.pages.dev` and all preview URLs. Login: one-time code sent to the owner's email. Set up by `.github/workflows/setup-access.yml` (run by hand, idempotent) |

The dashboard's functions check that a request really passed Access. They need the team domain and the application's audience tag; `deploy-dashboard.yml` reads both from Cloudflare (`access-ids.sh`) and sets them on every deploy. If it cannot, the deploy stops and the running version stays.

## One-time manual steps (the owner)

1. **Zero Trust:** open https://one.dash.cloudflare.com/, pick a team name and the **Free** plan.
2. **API token:** https://dash.cloudflare.com/profile/api-tokens → Create Token → Custom token, permissions (all *Account*):
   - Cloudflare Pages: Edit
   - Access: Apps and Policies: Edit
   - Access: Organizations, Identity Providers, and Groups: Edit

   Account resources: this account only.
3. **GitHub secret:** https://github.com/pogodin/dim-forge/settings/environments → `factory` → Add environment secret, name `CLOUDFLARE_API_TOKEN`, value = the token. The environment gives it only to runs from `main` ([factory-secrets.md](../factory-secrets.md)). Never commit the token or paste it in chat.

## Later

- GitHub as the login method (needs a GitHub OAuth app), instead of the email code.
- Move the GitHub token from the browser into a Worker.
