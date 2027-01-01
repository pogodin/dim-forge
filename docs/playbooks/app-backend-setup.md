# Playbook: app backend setup (accounts, keys, hosting) — gym-tracker MVP

A log of the one-time setup that gave the gym-tracker MVP its sign-in, server and AI assistant, and the factory its dashboard, 19–21 Dec 2026: every account and key we created, what went wrong, and how to do it in one pass for the next product. Written to reuse and to share.

No secret values appear here, only names, where each was created, scope and purpose.

The AI reviewer / self-merging PRs have their own playbook: [autonomous-merge-setup.md](autonomous-merge-setup.md). This one covers everything around it.

Related: [decision 0003 (hosting)](../decisions/0003-hosting-platform-proposed.md) · [factory secrets](../../ops/factory-secrets.md) · [Cloudflare setup](../../ops/cloudflare/README.md)

## Result in one picture

![Gym Tracker systems and tokens](img/gym-tracker-systems-and-tokens.png)

Red marks where keys live. The phone never holds a key: it only gets a one-hour Firebase ID token for its own user. All long-lived keys are GitHub secrets; workflows copy the ones the server needs into the Cloudflare Worker. (Snapshot from 21 Dec, taken just before `CLAUDE_CODE_OAUTH_TOKEN` was added; it is now set in both repos.)

## Timeline

| When (UTC) | What |
|---|---|
| 20 Dec 04:30 | Hosting chosen: Cloudflare (Pages, Access, Workers, D1) + Firebase only as app SDKs (Auth, push, crash reports). Decision 0003 |
| 20 Dec 05:35–05:51 | Owner created the Cloudflare account, Zero Trust Free and an API token; CI published the dashboard to Pages behind Access (email one-time code) |
| 20 Dec ~18:45 | gym-tracker default branch renamed `master` → `main`; CI trigger and docs fixed (gym-tracker#4, dim-forge#5) |
| 20 Dec 19:26 | Build agent asked for the app's one-time setup (Cloudflare, Claude key, Firebase, GitHub token) as a step-by-step file |
| 20 Dec 23:22 | Owner stuck on the Anthropic "create key" dialog and on adding GitHub secrets; file rewritten click-by-click |
| 21 Dec 04:07 | Owner couldn't find a $ spend limit in the Anthropic console; switched to prepaid $10 without auto-reload |
| 21 Dec 04:18–04:40 | Agent worked in the owner's Chrome (with permission): Firebase sign-in + Android app + SHA-1, Cloudflare Worker token, GitHub issues token. Owner pasted each value into GitHub secrets |
| 21 Dec 04:45–05:03 | Systems-and-tokens diagram drawn and reworked with the owner |
| 21 Dec 05:41 | All keys present; remaining work was the AI reviewer (see the other playbook) |

Owner time for this part: about an hour, mostly finding pages and copying keys.

## Accounts and keys

| Name (GitHub secret) | Repo | Created where, by whom | Scope | Why | Notes |
|---|---|---|---|---|---|
| `CLOUDFLARE_API_TOKEN` | dim-forge | Cloudflare → My Profile → API Tokens → Custom token, by owner | Account: Cloudflare Pages Edit; Access: Apps and Policies Edit; Access: Organizations, Identity Providers, and Groups Edit. This account only. Expires Dec 2027 | CI deploys the dashboard and sets up Access | |
| `CLOUDFLARE_API_TOKEN` (token `gym-tracker-worker`) | gym-tracker | Same page, by an agent in the owner's Chrome; owner copied the value | Account: Workers Scripts, D1, KV, R2, Queues (edit); Tail logs, Observability; Account Settings (read). No DNS, billing or members. No expiry | CI deploys the Worker, creates D1, runs migrations, sets Worker secrets | First made with Workers + D1 only, widened at the owner's request |
| `ANTHROPIC_API_KEY` (key `gym-tracker-dev`) | gym-tracker | Claude Console → API keys → Create key → "Somewhere else", by owner | Claude models, paid from prepaid balance | In-app AI assistant, called only by the Worker | $10 prepaid, auto-reload off = hard cap |
| `GH_ISSUES_TOKEN` (fine-grained PAT `gym-tracker-issues`) | gym-tracker | GitHub → Settings → Developer settings → Fine-grained tokens, by an agent in the owner's Chrome | Issues read/write on gym-tracker and dim-forge; no code. No expiry | When the in-app AI can't make a change, the Worker files an issue for developer agents | Needed the owner's 2FA "Confirm access" |
| Firebase project `gym-tracker-testing` | — | Firebase console, owner (existing project), configured by an agent | Auth: Anonymous, Email/Password, Google. Android app `ai.pogodin.gymtracker` with debug SHA-1 | User sign-in; the Worker verifies ID tokens | `google-services.json` is committed: not a secret, Firebase binds it to package + signing key |
| `android/app/debug.keystore` | gym-tracker | Committed by the build agent | Debug signing | Stable SHA-1: each CI APK installs over the last, Google sign-in keeps working | |

Keys for the reviewer and dashboard buttons (`CLAUDE_CODE_OAUTH_TOKEN`, `DECISION_SIGNING_KEY`, `DASHBOARD_GITHUB_TOKEN`, `FACTORY_MERGE_TOKEN`) are listed in [factory-secrets.md](../../ops/factory-secrets.md).

## Pitfalls and fixes

1. **No dollar spend limit in the Anthropic console.** `console.anthropic.com/settings/limits` now redirects to `platform.claude.com/spending/rate-limits`, which only shows rate limits. → Prepaid funds with **auto-reload off** is the cap. With a $0 balance the key doesn't work at all, so funds are needed anyway.
2. **"Where does your code run?" dialog** when creating an Anthropic key. → "Somewhere else" gives a normal API key (our server is on Cloudflare).
3. **API key vs subscription.** The in-app assistant uses the API key (pay per use from the balance). Agents and the AI reviewer run on the owner's Claude subscription (`claude setup-token`). If a repo has only `ANTHROPIC_API_KEY`, the reviewer falls back to it and spends the app's balance; set the OAuth token too.
4. **Setup instructions were too terse.** "Add a GitHub secret" wasn't enough; the owner didn't remember where. → Write click-by-click: direct URL, which button, what to copy, which field, the exact secret name, and how to check it's done.
5. **Secrets are shown once** (Cloudflare, Anthropic, GitHub PAT). An agent closed the tab with a fresh token once. → Keep the tab open until the owner has pasted it; if lost, regenerate.
6. **GitHub "Confirm access" (2FA)** appears before creating a PAT, often in a background tab the owner doesn't see. → Tell them which tab and which button ("Use your authenticator app").
7. **Agents never handle key values.** With permission an agent can click through consoles and create tokens, but the owner copies each value into GitHub secrets. Nothing goes into chat or files.
8. **Least privilege was too narrow.** Tokens scoped to today's task would need recreating next week. → Owner rule: scope tokens for the near future, still with no billing, DNS or member rights.
9. **Instructions assumed names that didn't exist.** The file said "create `gym-tracker-dev`" while the owner already had `gym-tracker-testing`. → Check what exists before writing steps.
10. **Agent sandbox can't reach `api.cloudflare.com` or `*.pages.dev`.** → All Cloudflare work runs in GitHub Actions with `CLOUDFLARE_API_TOKEN`. Similarly, the old app's lockfile pointed to `packages.atlassian.com`; rewrite to `registry.npmjs.org` to install.
11. **Zero Trust Free may ask for a card.** Nothing is charged on Free; warn the owner beforehand.
12. **`master` → `main` rename broke push CI silently.** `ci.yml` had `push: branches: [master]`; docs linked to `master`. → After a rename, grep workflows and docs for the old name.
13. **Wrong or vague pointers.** "The auto-merge thread asked you to check Settings → Actions" — the owner couldn't find that thread or tell which repo. A console link we sent had moved. → Always name the repo and give the direct URL; verify links before sending.
14. **Browser access is per request.** The owner lets agents use their Chrome only for a named task; ask again for anything else.
15. **Figma Make source isn't readable from the sandbox.** UI was built from the spec text and shown as screenshots for review.
16. **Show the picture first.** The owner wanted the systems-and-tokens diagram *before* being asked for keys. → For any setup with several systems, draw who talks to whom and where each key lives, then ask.
17. **The package name was taken.** The app was built as `com.gymtracker.app` before anyone checked it. Google Play said on the day of the upload that another app has that name, and the domain gymtracker.com belongs to someone else. The rename touched the code, both Firebase projects and every emulator flow. The name is permanent after the first upload. → Before the first build, check the name in Play Console and use a domain the owner controls, reversed: here `ai.pogodin.<app>`.

## What only the owner could do

Create accounts (Cloudflare, Zero Trust, Firebase, Anthropic billing); pay (prepaid funds); run `claude setup-token`; pass GitHub 2FA; paste every secret value; change repo settings (squash-only, auto-delete branches, Actions permissions and policies); merge the reviewer's own setup PRs.

## Checklist for the next product

1. Draw the systems-and-keys diagram; get a nod before asking for anything.
2. One click-by-click setup file: every account, key and repo setting, direct URLs, exact secret names, a final "check" step.
3. Check existing accounts and projects (Firebase, Cloudflare) before naming new ones.
4. Cloudflare: one custom token per repo, this account only, scoped for the next months; all Cloudflare actions via workflows.
5. Anthropic API: key via "Somewhere else", prepaid funds, auto-reload off.
6. Firebase: two projects, `<product>-dev` and `<product>-prod`; an id can never be changed. In each, enable the providers and add its own Android app: `<package>.dev` with the SHA-1 of the committed debug key, `<package>` with the SHA-1 of the store's signing key. Commit each `google-services.json` in the folder of its build. Every other key is made twice as well ([the standard](../../factory/lifecycle.md#5-environments)).
7. Owner pastes values; agent then verifies every secret name on the repo's secrets page.
8. Self-merging PRs: follow [autonomous-merge-setup.md](autonomous-merge-setup.md).
