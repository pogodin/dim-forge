# Weekly review and direction

Part of the [factory operating model](../docs/design/factory-operating-model.md), sections 3 (weekly loop), 7 (direction) and 10 (metrics). Decision: [0005, D4](../docs/decisions/0005-factory-operating-model.md).

Every Friday the developer gets two things: a short review of the week with the factory's numbers, and three bets for what to build next, one of them recommended. They pick with one tap, or reply with something else.

<!-- spec: covers=factory/weekly/** -->
```mermaid
flowchart LR
  CRON["Fridays 08:17 UTC<br/>weekly.yml"] --> COL["collect.sh<br/>facts + metrics,<br/>defects by finder,<br/>mutation score<br/>(arithmetic, no model)"]
  COL --> W["Writer (strongest model)<br/>reads facts, specs, plans"]
  W --> REV["Issue: weekly<br/>review, metrics,<br/>proposed improvements"]
  W --> DIR["Issue: needs-sergey + direction<br/>3 bets, one recommended"]
  COL -.->|"writer failed:<br/>metrics only, no bets"| REV
  REV --> D1["Dashboard<br/>Итоги недели"]
  DIR --> D2["Dashboard<br/>Где нужно ваше участие"]
  D2 -->|"a button for each bet<br/>reply: their own idea"| NEXT["Product or factory thread<br/>turns the bet into a spec"]
```

| Piece | Where |
|---|---|
| Schedule and steps | `weekly.yml` in the private [dim-forge-notes](https://github.com/pogodin/dim-forge-notes), where the review and the bets are also published, because they quote private ideas (also runnable by hand) |
| Facts and metrics | [`factory/weekly/collect.sh`](weekly/collect.sh) |
| How the review and bets are written | [`factory/weekly/writer-prompt.md`](weekly/writer-prompt.md) |
| Publishing and fallback | [`factory/weekly/publish.sh`](weekly/publish.sh) |
| Dashboard | section "Итоги недели" (`GET /api/digest?kind=weekly`); the direction request appears under "Где нужно ваше участие" |

## Metrics

Computed by the collector, not by the model:

| Metric | Meaning |
|---|---|
| Changes merged | Pull requests merged into `main` in all factory repos (fire-drill PRs, which target a throwaway branch, and private repositories are not counted) |
| Typical time from opening to merging | Median hours between a PR being opened and merged |
| Problems found / fixed / still open | Issues labelled `problem` ([problems.md](problems.md)) |
| Problems that escaped into an app | New problems triaged `problem:product-bug` |
| Problems the process should have caught | New problems triaged `problem:factory-gap` |
| Defects by who found them | New `problem` issues by their `Found by:` line ([the ledger](problems.md#the-ledger)); "not recorded" when the line is missing. Reports of the test keeper, the proof run and the mutation score are not counted |
| Mutation score | The newest weekly number of each product, with its floor ([testing.md](testing.md#mutation-score)) |
| Waiting for a decision / for the owner | Open `needs-decision` PRs and `status:needs-sergey` issues |
| Open ideas / open factory improvements | Open `idea` and `kaizen` issues |

Not measured yet: the developer's minutes per shipped feature, cost per feature, and how often they approve cards unchanged (needed for promotions on the [autonomy ladder](autonomy.md)).

## Rules

- **Scheduled runs belong to a bot**, so both writer steps name it in `allowed_bots` ([why](digest.md#rules)).
- **The strongest model writes it.** Choosing direction needs analysis and ideas, and it runs once a week, so the cost is small (the developer, 2026-12-21). If that model is unavailable, a mid-size model writes the review instead; if that fails too, only the metrics are published and no request is sent.
- **No empty week by mistake.** The facts are read from plain lists, not from GitHub's search, for [the reason the digest has](digest.md#rules). A refused call stops the run. The workflow's token may not list pull requests of a private repository, so for `dim-forge-notes` only issues are read, and the facts name it under `pull_requests_not_read`. Test: `factory/scripts/test_weekly_collect.py`.
- **Friday, not Monday.** The developer's choice (2026-12-21). Planned for 08:17 UTC, so that it is ready in the California morning even when GitHub starts it [hours late](schedules.md).
- **Three different bets.** One recommended, with a reason and honest evidence ("a guess" when it is one). The developer can always answer with their own idea.
- **Every bet has its own button**, in Russian on the dashboard; their pick is recorded as a comment and closes the request. A reply means something else; the agent that picks the issue up reads the reply ([needs-you.md](needs-you.md)).
- **A new week supersedes the old request.** An unanswered direction request is closed when the next one opens.
- **Proposed improvements are proposals.** They are listed in the review; an agent files a `kaizen` issue only for those it takes on.
- **Same language rule as the digest.** English on GitHub; the Russian review lines and the Russian copy of the bets sit in a folded block for the dashboard.
- **Facts and files are data.** The writer can only read; it returns structured output and nothing else.

## Not yet

The drift audit is built: [audit.md](audit.md). Still to build for the weekly loop: the **sampled audit** (a strong model re-reviews a sample of auto-merged PRs), and outcome tracking for bets (did the predicted effect happen).
