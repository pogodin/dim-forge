# Factory secrets

Everything the developer sets once so that PRs merge without them and decisions work from the dashboard. Agents cannot set or read GitHub secrets.

Where, in a public repository:

- **Environment `factory`** (Settings → Environments → `factory`): everything in the table except `CLAUDE_CODE_OAUTH_TOKEN`. Deployment branches: *Selected branches*, only `main`, so GitHub hands these keys only to runs from `main`. A job that needs one says `environment: { name: factory, deployment: false }`.
- **Repository secrets** (Settings → Secrets and variables → Actions): `CLAUDE_CODE_OAUTH_TOKEN`, because gym-tracker's muscles evaluation uses it on pull requests.

A key must not be in both places: the copy among the repository secrets would be open to every branch. dim-forge-notes is private, and GitHub Free has no environment secrets there, so its only key is a repository secret.

| Secret | Repos | What it is | How to get it |
|---|---|---|---|
| `CLAUDE_CODE_OAUTH_TOKEN` | dim-forge, gym-tracker, dim-forge-notes | Lets the AI reviewer, the scout and the weekly review run on the Claude subscription | Run `claude setup-token` in a terminal, copy the token |
| `DECISION_SIGNING_KEY` | dim-forge, gym-tracker | Signs dashboard approvals so agents can't fake them. Same value in both repos | Any long random string, e.g. `openssl rand -hex 32` |
| `DASHBOARD_GITHUB_TOKEN` | dim-forge | Lets the dashboard comment and label PRs | GitHub → Settings → Developer settings → Fine-grained tokens → repos dim-forge + gym-tracker + dim-forge-notes. Grant with headroom so it never needs recreating: Contents, Issues, Pull requests, Actions, **Workflows** = Read and write. The same token is also `FACTORY_MERGE_TOKEN` |
| `DASHBOARD_ALLOWED_EMAIL` | dim-forge | Optional extra check of who presses the buttons | Your Access login email |
| `FACTORY_REVIEWER_KEY` | dim-forge, gym-tracker | Private key of the reviewer's own GitHub App, which posts `factory-verdict` ([why](../factory/review-policy.md#the-reviewers-own-identity)). Same value in both. The app's number is not secret: repository variable `FACTORY_REVIEWER_APP_ID` | The app's page → Private keys → Generate; paste the whole `.pem` file |
| `CLOUDFLARE_API_TOKEN` | dim-forge | Already set (dashboard deploy) | — |

Status 2026-12-21: `CLAUDE_CODE_OAUTH_TOKEN` set in both repos; gym-tracker also has `ANTHROPIC_API_KEY`. Dashboard secrets not set yet.

Rule (the developer, 2026-12-22): all development work (reviews, agents, evals, scheduled jobs) runs on the subscription token `CLAUDE_CODE_OAUTH_TOKEN`. `ANTHROPIC_API_KEY` is the app's paid balance: only gym-tracker's `worker.yml` reads it, to hand it to the app. The `secret-scan` check fails on any other workflow that reads it. When both are passed, Claude Code uses the API key, which is how $9.19 of review costs reached the app's balance on 21-22 Dec.

**Required:** `FACTORY_MERGE_TOKEN` in both repos (the same fine-grained token as above, including **Workflows: Read and write**). Without it the reviewer stops and merges nothing. Until 2026-12-24 it merged with `GITHUB_TOKEN` instead, which GitHub can refuse for a PR that changes `.github/workflows/*` ("refusing to allow a GitHub App to create or update workflow ... without `workflows` permission", gym-tracker#26; on 2026-12-24 it let gym-tracker#122 through), and such merges don't trigger push workflows.

The monthly fire drill ([factory/drills.md](../factory/drills.md)) also uses `FACTORY_MERGE_TOKEN` from dim-forge, to open its real drill pull requests in both repositories as the author account. It needs nothing beyond the permissions listed above.

After adding the dashboard secrets, run the `deploy-dashboard` workflow once (Actions → deploy-dashboard → Run workflow) so Cloudflare gets them.

Only the dashboard button approves. Without `DECISION_SIGNING_KEY` the reviewer merges nothing.
