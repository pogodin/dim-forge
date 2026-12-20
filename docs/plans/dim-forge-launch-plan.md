# dim-forge: launch plan (fast track)

Status: **draft v2**, rebuilt 2026-12-20 for a days-not-months pace at Sergey's request.
Related: [charter](../charter/project-charter.md) · [core concepts](../charter/core-concepts.md) · [decision 0001](../decisions/0001-pilot-product-gym-app.md) · [decision 0002](../decisions/0002-mobile-stack-proposed.md) · [gym app requirements](https://github.com/pogodin/gym-tracker/blob/master/docs/product/product-requirements.md) · [code review](https://github.com/pogodin/gym-tracker/blob/master/docs/product/existing-code-review.md)

## 1. Goal

Build the dim factory (`dim-forge`) now, and prove it by taking `gym-tracker` to a working MVP on Sergey's phones within about a week. Sergey decides at four gates; agents do the rest.

## 2. Schedule

| Day | What happens | Sergey | Output |
|---|---|---|---|
| **Day 0** (20 Dec) | Factory skeleton: dim-forge repo structure, docs migrated, pipeline definition, gate labels, CI on gym-tracker (lockfile fix, unit tests for business rules, protected `spec/`), dashboard v0 (Gate Inbox) | Nothing; check in at the end of the day | Green CI, dashboard running locally |
| **Day 1** (21 Dec) | Feature interview + UI walkthrough: 2 calls of ~45 min. Same day: spec PR and architecture PR | **Gate 1 spec, Gate 2 architecture** | Approved spec v1 and architecture |
| **Day 2–3** | 2–3 builders in parallel on MVP slices: data-safety fixes, gaps (progress, editing history), AI-adaptable UI (two quick prototypes in the morning of day 2, Sergey picks one) | Picks the AI-UI option (10 min) | MVP code, all checks green |
| **Day 4** | Test builds on both phones; deliberate regression drill | **Gate 3 acceptance** on his phones | MVP accepted, or a short fix list |
| **Later** | Store release | **Gate 4 release** | Depends on Apple/Google accounts and store review (usually 1–3 days) |

Realistic caveats: the interview may surface more than fits in two days (extra features go to a v2 backlog); iPhone test builds need an Apple Developer account ($99/year); Android test builds need only an APK or a Google Play developer account ($25 once).

## 3. How it works

- **GitHub is the factory floor.** Each gate is a pull request labeled `gate:spec`, `gate:architecture`, `gate:acceptance` or `gate:release`. Merging the PR is Sergey's approval; a comment plus `status:sent-back` sends it back (see factory/gates.md).
- **Dashboard** (`dim-forge/dashboard/`, React + TypeScript): first screen is the **Gate Inbox** (what waits for Sergey, with summary, evidence, approve / send back). Second: pipeline board (8 stages). Later: cost and run log. A Claude Code plugin comes after the web version.
- **Spec** lives in `gym-tracker/spec/` (protected; builders cannot edit it). Scenarios: Maestro YAML for end-to-end flows, tests-as-data for business rules.
- **Agents**: interviewer/spec writer, architect, experimenter, 2–3 builders, release agent, weekly Kaizen review. Checks run in GitHub Actions, outside agents' reach.

## 4. Roles

| Sergey | Claude, automatically |
|---|---|
| Answers interview questions, approves spec and architecture | Asks the questions, writes spec, architecture, experiment prototypes |
| Picks the AI-UI option | Writes code and tests, runs all checks on every change |
| Tests builds on his phones, presses release | Builds and uploads test builds, prepares store listings |
| Owns Apple/Google accounts and the subscription | Tracks cost, proposes factory improvements |

## 5. Budget and subscription

This pace runs several agents at once for days. On Pro ($20) Sergey used 27% of a 5-hour window in about 30 minutes of chat, so Pro will stall the factory.

Current individual plans ([claude.com/pricing](https://claude.com/pricing), checked 2026-12-20): Pro $20/month (1x), **Max $100/month (5x Pro)**, **Ultra $200/month (10x Pro weekly, no 5-hour limit on verified accounts)**. Upgrades are prorated for the rest of the billing period. Extra usage beyond limits can be bought as usage credits at API rates (set a monthly cap first).

Recommendation: **Max ($100) now**; switch to Ultra if the 5-hour limit stops work during the build days. How: claude.ai → Settings → Billing → change plan.

## 6. Factory metrics

Sergey's minutes per feature · waiting time at gates vs agent time · share of builder PRs passing holdout scenarios first try · regressions caught before staging · usage per feature.
