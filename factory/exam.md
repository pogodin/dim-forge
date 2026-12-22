<!-- spec: covers=dashboard/server/exam.ts,dashboard/functions/api/exam.ts,dashboard/src/Exam.tsx -->
# The factory's exam: six questions with numbers

Sergey's goal (2026-12-22) is the factory itself; the gym app is the example it is built on. "The factory works" needs a definition that can be checked, so the month plan ([docs/plans/2026-12-22-review-and-next-month.md](../docs/plans/2026-12-22-review-and-next-month.md), section 3) sets an exam of six questions. This document says where each number comes from. The dashboard shows them under "Экзамен фабрики".

```mermaid
flowchart LR
  GH["GitHub, both repositories:<br/>pull requests merged into main,<br/>dashboard button comments,<br/>issues by label,<br/>fire-drill report,<br/>scheduled runs"] --> API["GET /api/exam<br/>counts at request time,<br/>cached 5 minutes"]
  API --> ROWS["Six rows:<br/>question, today's number,<br/>target for the month"]
  ROWS --> DASH["Dashboard<br/>Экзамен фабрики"]
```

Nothing is stored and no workflow runs: the numbers are counted from GitHub when the page is opened, so they cannot go stale and need no new job. Counting starts on 2026-12-20, the factory's first working day.

| # | Question | Counted as | Honest gap |
|---|---|---|---|
| 1 | Empty repository to first self-merged change and live server | Not counted | Needs the second product (plan step 7); until then the row says "not measured" |
| 2 | Changes made with no session and no person | Pull requests merged into `main` whose head branch starts with `ai-build/`, and how many of the newest merges in a row are such | The build loop is off, so today this is 0 |
| 3 | Owner's attention per merged change | Dashboard approvals + send-backs (comments "Approved by Sergey" / "Sent back by Sergey") + `status:needs-sergey` issues, per 10 merged changes | Counts his clicks, not his minutes; chat time is invisible to GitHub |
| 4 | Defects found after the merge | Issues labelled `problem`, total and open | Does not yet say who found it, a person or a check; that needs a label on the issue |
| 5 | Do the checkers still check | Counts from the newest fire-drill report title; scheduled digest runs that succeeded in a row | Only the digest schedule is watched, as the daily one |
| 6 | Cost of a merged change | Not in money. Proxies: reviewer runs per merged change, median hours from opening to merging | The reviewer runs on a subscription, so there is no bill per change to read |

Rules:

- **A row never shows a guess.** Each row carries a state: measured, partly measured, not measured. The dashboard prints it under the number.
- **Fire-drill PRs do not count.** Only pull requests whose base is `main` are counted ([drills.md](drills.md)).
- **Targets live in the plan.** The target column repeats the plan's 30-day targets; when the plan changes them, change `examRows` in `dashboard/server/exam.ts` in the same PR.
- The texts of the rows are Russian because the dashboard is Sergey's own screen; everything on GitHub stays English.

Next, in order of value: a `found-by:person` label on problem issues (question 4), the head-branch prefix of the build loop confirmed when it is switched on (question 2), and the same numbers handed to the weekly review so the direction card can argue from them.
