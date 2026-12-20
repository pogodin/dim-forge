# Dashboard

Factory dashboard. **v0 = Gate Inbox**: every open PR with a `gate:*` label across the factory's repos, with its summary, check status and how long it has waited, plus Approve and Send back.

![Gate Inbox v0 (demo data)](screenshot-v0.png)

## Run locally

```bash
cd dashboard
npm install
npm run dev        # http://localhost:5173
```

Without a token it shows demo data. To see real gates, paste a GitHub fine-grained token (repos: dim-forge, gym-tracker; permissions: Pull requests and Issues read/write, Contents read/write for merging, Commit statuses and Checks read). It is kept only in this browser's localStorage. Or put `VITE_GITHUB_TOKEN=...` in `dashboard/.env.local` (git-ignored).

## Hosting

Published to Cloudflare Pages behind Cloudflare Access (only Sergey can open it). Setup and manual steps: [ops/cloudflare](../ops/cloudflare/README.md).

## Actions

- **Approve** merges the PR (squash). Agents open PRs under Sergey's GitHub account, so GitHub's own "Approve" review is not available to him; merging is the decision. Disabled while checks fail or the PR is a draft.
- **Send back** posts the reason as a comment and adds `status:sent-back`. The agent revises and removes the label.

## Next

Pipeline board (8 stages from `factory/pipeline.yaml`), then cost and run log, then a Claude Code plugin.

## Checks

`npm test` (unit tests for inbox logic), `npm run build` (typecheck + build). Run in CI by `.github/workflows/dashboard.yml`.
