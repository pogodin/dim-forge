<!-- spec: covers=dashboard/src/**,dashboard/server/**,dashboard/functions/** -->
# Dashboard

Project status page for the owner: https://dim-forge-dashboard.pages.dev (behind Cloudflare Access).

One screen, top to bottom: goal and progress, **where the owner is needed** (what, when, how long), the plan with dates, who does each stage and its status, what is in progress, what is done, and decisions made. UI text is in Russian, because the owner reads it; code and docs stay in English.

![Status page](screenshot.png)

## Where the data comes from

Two sections are **live** from GitHub through Pages Functions (`functions/api/*`, token kept server-side): **Нужно ваше решение** (PRs labelled `needs-decision`) and **Где нужно ваше участие** (open issues/PRs labelled `status:needs-owner`, shown in full with screenshots and buttons, in Russian when the issue carries a Russian copy, with a button per option when it offers a choice, see [factory/needs-you.md](../factory/needs-you.md)). Images from the factory repos are served by `/api/file`. Everything else comes from [`factory/status.json`](../factory/status.json), rebuilt and redeployed on every merge to `main` that touches that file.

**Rule for agents:** when you finish a step, start one, need the owner, or a decision is made, update `factory/status.json` in the same PR. Keep the text plain Russian, short, no jargon. Fields:

| Field | Meaning |
|---|---|
| `updated` | ISO time of the update (UTC) |
| `title`, `goal`, `eta`, `etaNote` | Headline, why, expected result date, "в графике" / "отстаём на N дней" |
| `needsYou[]` | **Fallback only**, shown when the live list can't load. To ask the owner for something, open a `status:needs-owner` issue instead ([needs-you.md](../factory/needs-you.md)) |
| `plan[]` | `when`, `title`, `detail`, `who`, `status` (`done`, `active`, `next`, `waiting`), `doneOn` |
| `inProgress[]` | `title`, `detail`, `since`, `idle: true` if not started |
| `done[]` | `date`, `text`, newest last |
| `decisions[]` | `status` (`accepted`, `proposed`), `title`, `detail`, `date`, `link` to the decision record |

Items that also carry the `must-read` label are shown first, tagged «Важно, прочитать», with their check questions as choices; the main button unlocks after right answers, and a wrong pick is reported to the agent as a reply ([attention.md](../factory/attention.md)).

`npm test` fails if the file is malformed, so a bad edit cannot be deployed.

## Run locally

```bash
cd dashboard
npm install
npm run dev        # http://localhost:5173
```

## Decisions section ("Нужно ваше решение")

Live, not from `status.json`: the page calls `GET /api/decisions`, a Cloudflare Pages Function (`functions/api/`, logic in `server/decisions.ts`) that lists open PRs labeled `needs-decision` in both factory repos and reads the decision card the AI reviewer left. The label is set only when the other checks are green and the PR has no conflict, so a card in the list can be merged ([review policy](../factory/review-policy.md), "One decision, one press"). PRs whose base branch is `integration/...` are skipped: those are fire-drill PRs against a throwaway branch ([factory/drills.md](../factory/drills.md)), not decisions. `src/cardRows.ts` lays the card out in reading order: Проблема, Решение, Плюсы, Trade-offs (what we give up by choosing this option), Альтернативы (always a numbered list, each with a short Плюс / Минус / Чем жертвуем; `src/alternatives.ts`), Было / Станет (only when given), Совет ревьюера. Older cards show their «Зачем» as the problem.

When the PR changes a screen, before/after screenshots stand side by side right after the problem, with the changes framed and «Что поменялось» underneath (`server/shots.ts`, `src/Shots.tsx`, [factory/ui-shots.md](../factory/ui-shots.md)); the Было / Станет text is then left out.

Every card has a comment box, always visible, and two buttons. Unsent text is kept in `localStorage` (`src/draft.ts`), so refreshes and new commits never wipe it; cards are keyed by PR, not commit.

- **Одобрить** → `POST /api/decide`: posts a comment with an HMAC signature of `repo#pr@sha by=account` and adds `decision:approved`. Any text in the box goes into the same comment as the owner's note (it does not block the merge). The ai-review workflow checks the signature and merges once CI is green. Agents don't have the key, so they can't fake an approval. A second press posts nothing new. Who decides about which repository comes from `factory/decision/people.json` (`server/people.ts`, [rules](../factory/owners.md)): in a product that belongs to somebody else the request is refused.
- **Не моё** (a box above Одобрить, on cards that the review workflow gave a `mark`) → sent with the approval as `notMine`. Posts one more comment: a line for `factory/decision/cases.yaml`, signed over the kinds of change in the card, which come from the card itself and never from the browser. If the card was written again after they opened the page, the press is refused and they reload. What agents may do with it: [decision.md](../factory/decision.md#their-answers-become-cases).
- **Отклонить** (text required) → comment with the owner's reason + `status:sent-back`; the author agent revises.
- A card names the commit it was written for (`<!-- ai-review:card sha=... -->`). The list shows a card only while that commit is the PR's head, and `/api/decide` signs only that commit, so an approval never reaches a commit the owner was shown no card for. After a push the card leaves the list until the new commit is reviewed and green. Cards from before 2026-12-28 name no commit and keep the old rule: if the agent pushed after the card was shown, the button refuses and asks to reload.

The GitHub token lives only in Cloudflare (Pages secrets, set by `deploy-dashboard.yml` from GitHub secrets). Access protects `/api` like the rest of the site; before any function runs, `functions/api/_middleware.ts` verifies the token Access signs for each request (`server/access.ts`), because the plain email header alone could be forged by a request that did not pass Access. Setup: [factory secrets](../ops/factory-secrets.md).

## Digest section ("Что изменилось")

Live: `GET /api/digest` returns the newest issue labelled `digest` (written daily by `.github/workflows/digest.yml`, see [factory/digest.md](../factory/digest.md)). The section is hidden when there is no digest yet or the API is unreachable. The same component shows the weekly review as **Итоги недели** (`GET /api/digest?kind=weekly`, issues labelled `weekly`, see [factory/weekly.md](../factory/weekly.md)). and the latest fire-drill report as **Учебные тревоги** (`?kind=drill`, issues labelled `drill`, see [factory/drills.md](../factory/drills.md)).

Requests, the weekly review and the idea count also come from the private `pogodin/dim-forge-notes` (`server/notes.ts`). While `GITHUB_TOKEN` cannot read it, only that part is missing.

## "Сейчас делается" is live

`GET /api/work` (`server/work.ts`) lists the open pull requests into `main` of the factory repositories at request time, with where each stands: waiting for the owner, sent back by them, returned by the reviewer, or in AI review. Dependabot updates are only counted. Fire-drill pull requests are never listed. `src/Work.tsx` shows the hand-written `inProgress` list of `factory/status.json` only while the API is unreachable. Nothing English is shown: each line is the Russian sentence from the hidden `<!-- ru: ... -->` line of the pull request description (rule in `CLAUDE.md`, "Merging"), the product's name and the state in Russian, and the number as a link. A pull request without that line says so. What stays hand-written in `status.json`: the stages, the date card, done and decisions; the daily digest reports when that part is old ([factory/digest.md](../factory/digest.md)).

## Exam section ("Экзамен фабрики")

Live: `GET /api/exam` (`server/exam.ts`) counts six numbers from GitHub at request time: proposals (`idea` issues), pull requests merged into `main`, dashboard approvals and send-backs, issues by label, the newest fire-drill report and scheduled digest runs. It also reads the newest scheduled start of each workflow that must start by itself (`WATCHED` in `server/exam.ts`) and says in row 5 when one is later than its period plus slack. What each row means and what it cannot see yet: [factory/exam.md](../factory/exam.md). The section is hidden when the API is unreachable.

## Map section ("Карта")

Draws the factory's diagrams from [`docs/design/factory-operating-model.md`](../docs/design/factory-operating-model.md), read at build time. A Mermaid block appears on the dashboard only if the line before its code fence is `<!-- map: id -->`. Docs stay in English; the Russian title the owner sees for each id is in `TITLES` in `src/diagrams.ts` (a test fails if one is missing). Logic: `src/diagrams.ts`, view: `src/Map.tsx`. Mermaid loads lazily, when a diagram is first opened. A change under `docs/design/` rebuilds and redeploys the dashboard.

## Checks

`npm test`, `npm run build`. Run in CI by `.github/workflows/dashboard.yml`.
