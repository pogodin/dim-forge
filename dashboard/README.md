# Dashboard

Project status page for Sergey: https://dim-forge-dashboard.pages.dev (behind Cloudflare Access).

One screen, top to bottom: goal and progress, **where Sergey is needed** (what, when, how long), the plan with dates, who does each stage and its status, what is in progress, what is done, and decisions made. UI text is in Russian, because Sergey reads it; code and docs stay in English.

![Status page](screenshot.png)

## Where the data comes from

Everything on the page comes from [`factory/status.json`](../factory/status.json). There is no token and no live API call: the page is rebuilt and redeployed on every merge to `main` that touches that file.

**Rule for agents:** when you finish a step, start one, need Sergey, or a decision is made, update `factory/status.json` in the same PR. Keep the text plain Russian, short, no jargon. Fields:

| Field | Meaning |
|---|---|
| `updated` | ISO time of the update (UTC) |
| `title`, `goal`, `eta`, `etaNote` | Headline, why, expected result date, "в графике" / "отстаём на N дней" |
| `needsYou[]` | `when`, `title`, optional `detail`, `time` (how long it takes him), `now: true` for what blocks work right now. Remove an item once done |
| `plan[]` | `when`, `title`, `detail`, `who`, `status` (`done`, `active`, `next`, `waiting`), `doneOn` |
| `inProgress[]` | `title`, `detail`, `since`, `idle: true` if not started |
| `done[]` | `date`, `text`, newest last |
| `decisions[]` | `status` (`accepted`, `proposed`), `title`, `detail`, `date`, `link` to the decision record |

`npm test` fails if the file is malformed, so a bad edit cannot be deployed.

## Run locally

```bash
cd dashboard
npm install
npm run dev        # http://localhost:5173
```

## Next

One-tap Approve / Send back on gate PRs (needs a server-side GitHub token in a Cloudflare Worker, not in the browser). Earlier Gate Inbox code is in git history (PR #1).

## Checks

`npm test`, `npm run build`. Run in CI by `.github/workflows/dashboard.yml`.
