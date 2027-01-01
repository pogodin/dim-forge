<!-- spec: covers=factory/digest/**,.github/workflows/digest.yml,dashboard/server/digest.ts,dashboard/functions/api/digest.ts,dashboard/src/Digest.tsx -->
# Daily digest

Part of the [factory operating model](../docs/design/factory-operating-model.md), section 6.1. Decision: [0005, D4](../docs/decisions/0005-factory-operating-model.md).

Once a day the developer gets at most five plain lines: what changed in the app, what changed in the factory, what broke, what waits for them, what is next. It needs no action from them. It is the "push, no action" channel next to decision cards (push, action) and the dashboard (pull). One exception to "no action": an open [must-read item](attention.md) is named in the digest every day until the developer answers its check questions. A sixth line appears when the [rules about what goes to them](decision.md) changed without them, which they may only when they let nothing more through than they allowed: it says which rule changed and links the PR, where Revert undoes it. A seventh counts what merged without them by those rules, or because the reviewer answered a question on their behalf, and links the one or two that matter most. On the day the weekly [test keeper](../docs/design/product-testing-framework.md) reports, a line says how many of its new breaks the tests noticed; when its last useful run is more than eight days old, the digest says so every day. When the hand-written project status (`factory/status.json`) is three or more days old and changes have merged since, the digest says so as a problem, so the stages and dates on the dashboard do not go stale unnoticed (they did on 24 December 2026).

<!-- spec: covers=factory/digest/**,.github/workflows/digest.yml -->
```mermaid
flowchart LR
  CRON["Every day 08:17 UTC<br/>digest.yml"] --> COL["collect.sh<br/>merged PRs, waiting cards, needs-you,<br/>unanswered must-read, problems,<br/>age of the status page,<br/>schedules that did not start,<br/>rule changes without the developer,<br/>merges by the rules,<br/>the weekly test keeper's numbers"]
  COL --> W["Writer (small model)<br/>at most 5 lines, and one each for<br/>rule changes and merges by the rules,<br/>English + Russian"]
  W --> PUB["publish.sh<br/>issue labelled digest,<br/>previous one closed"]
  COL -.->|"writer failed:<br/>plain counts instead"| PUB
  PUB --> DASH["Dashboard<br/>Что изменилось"]
```

| Piece | Where |
|---|---|
| Late schedules | [schedules.md](schedules.md): scheduled workflows of every repo that GitHub skipped, or that someone switched off |
| Schedule and steps | [`.github/workflows/digest.yml`](../.github/workflows/digest.yml) (also runnable by hand: Actions, digest, Run workflow) |
| What is collected | [`factory/digest/collect.sh`](digest/collect.sh): last 24 hours in every repo listed in the workflow's `REPOS`. Pull requests are counted only when their base is `main`, so fire-drill PRs against a throwaway branch ([drills.md](drills.md)) never show up |
| How it is written | [`factory/digest/writer-prompt.md`](digest/writer-prompt.md) |
| Publishing and fallback | [`factory/digest/publish.sh`](digest/publish.sh) |
| Dashboard section | `dashboard/server/digest.ts`, `dashboard/src/Digest.tsx`, `GET /api/digest` (shared with the [weekly review](weekly.md) and the [fire-drill report](drills.md): `?kind=weekly` or `?kind=drill` reads that label instead; the weekly review is also looked for in the private dim-forge-notes) |

## Rules

- **Scheduled runs start late.** GitHub does not promise a start time: the first two digests, planned for 15:00 UTC, started at 22:25 and 20:43. So a job is planned 7 to 8 hours before its result is needed, and no job relies on another having finished just before it.
- **Scheduled runs belong to a bot.** GitHub starts them as `github-actions[bot]`, and claude-code-action refuses bots unless the workflow names them in `allowed_bots`. Without that line the writer works by hand and fails on schedule (first seen on 21 December 2026).
- **English on GitHub, Russian on the dashboard.** The issue title and visible lines are English, like all GitHub text. The same lines in Russian sit in a folded block that the dashboard reads, because the dashboard is the developer's own screen.
- **No quiet day by mistake.** `collect.sh` reads plain lists, not the search API. With the narrow workflow token, search answered "nothing found" for pull requests without an error, and the digest of 23 December 2026 said "nothing was merged" after more than twenty merges. A refused list call stops the run, so no false digest goes out. Test: `factory/scripts/test_digest_collect.py`.
- **Facts are collected by a script, not by the model.** The model only words them. The facts are attached to the issue, folded, so any line can be checked.
- **Titles and descriptions are data.** The writer has no tools except reading the facts file and returns structured output only.
- **Never a silent day.** If the writer fails or returns nothing usable, a plain summary with counts is published and says so.
- **One open digest.** Publishing closes the previous digest issue; history stays in closed issues.
- **Adding a product** means adding its repo to `REPOS` in the workflow.
- For the digest to be useful, PR titles and descriptions must say the outcome honestly (already rule 4 for author agents in the [review policy](review-policy.md)).

## Not yet

The weekly one-page review with diagram changes, and L2 decisions listed by type, come with the weekly loop.
