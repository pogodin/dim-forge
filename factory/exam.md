<!-- spec: covers=dashboard/server/exam.ts,dashboard/functions/api/exam.ts,dashboard/src/Exam.tsx -->
# The factory's exam: six questions with numbers

The developer's goal (2026-12-22) is the factory itself; the gym app is the example it is built on. "The factory works" needs a definition that can be checked, so the month plan ([docs/plans/2026-12-22-review-and-next-month.md](../docs/plans/2026-12-22-review-and-next-month.md), section 3) sets an exam of six questions for the factory. This document says where each number comes from. The dashboard shows them under "Экзамен фабрики".

```mermaid
flowchart LR
  GH["GitHub, both repositories:<br/>proposals (idea issues),<br/>pull requests merged into main,<br/>dashboard button comments,<br/>issues by label,<br/>fire-drill report,<br/>scheduled runs"] --> API["GET /api/exam<br/>counts at request time,<br/>cached 5 minutes"]
  API --> ROWS["Six rows:<br/>question, today's number,<br/>target for the month"]
  ROWS --> DASH["Dashboard<br/>Экзамен фабрики"]
```

Nothing is stored and no workflow runs: the numbers are counted from GitHub when the page is opened, so they cannot go stale and need no new job. Counting starts on 2026-12-20, the factory's first working day.

| # | Question | Counted as | Honest gap |
|---|---|---|---|
| 1 | Proposals the factory brought to the developer, and what they answered | Issues labelled `idea` ([ideas.md](ideas.md)), including the private dim-forge-notes: how many, how many carry both a `Source:` and a `Why:` line, how many they took (closed as completed) and declined (closed as not planned) | "Expected effect" is read from the `Why:` line only; nobody checks later whether the effect came |
| 2 | Time from their "yes" to a result they can try | Not counted | A decision is not yet linked to the change that delivers it; needs a `Decision:` link in the PR description |
| 3 | Their attention per change, and whether everything important went through them | Dashboard approvals + send-backs (comments "Approved by Sergey" / "Sent back by Sergey") + `status:needs-sergey` issues, per 10 merged changes | Counts their clicks, not their minutes. Whether each merged change to features, look, money or architecture traces to their decision is not counted yet; the same `Decision:` link would give it |
| 4 | Defects found after the merge | Issues labelled `problem`, total and open | Does not yet say who found it, a person or a check; that needs a label on the issue |
| 5 | Do the checkers still check | Counts from the newest fire-drill report title; scheduled digest runs that succeeded in a row; for each workflow that must start by itself (digest, factory memory, drift audit, fire drill), whether its last scheduled start is older than its period plus slack, shown as its own line under the row and as a warning when something is late | GitHub starts schedules late, sometimes by hours (the 21 December digest started 7 hours late), so the slack is wide: 12 hours for a daily job, a day for a weekly one, two days for the monthly one. A job that is late by less is not flagged. The scout and the weekly review run in the private notes repository and are not watched here |
| 6 | Cost of a merged change | Not in money. Proxies: reviewer runs per merged change, median hours from opening to merging | The reviewer runs on a subscription, so there is no bill per change to read |

The questions follow what the developer asked of the factory (2026-12-22): it helps them as much as it can and does not run on its own. So the exam does not ask how much was built without them. It asks whether the factory brings them good proposals, carries out their decisions fast, keeps the important choices with them, and stays reliable.

Rules:

- **A row never shows a guess.** Each row carries a state: measured, partly measured, not measured. The dashboard prints it under the number.
- **Fire-drill PRs do not count.** Only pull requests whose base is `main` are counted ([drills.md](drills.md)).
- **Targets live in the plan.** The target column repeats the plan's 30-day targets; when the plan changes them, change `examRows` in `dashboard/server/exam.ts` in the same PR.
- The texts of the rows are Russian because the dashboard is the developer's own screen; everything on GitHub stays English.

Next, in order of value: a `Decision:` link in PR descriptions (questions 2 and 3), a `found-by:person` label on problem issues (question 4), and the same numbers handed to the weekly review so the direction card can argue from them.
