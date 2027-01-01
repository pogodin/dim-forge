# dim-forge

> **Main goal (the owner, 22 December 2026).** Build a factory that is very good at producing products: any products, any startups. The gym app ([gym-tracker](https://github.com/pogodin/gym-tracker)) is a means to that end, not the goal. We build it to develop and test the factory. When the two compete, the factory comes first.
>
> **Who decides.** The factory does not run by itself. It does as much of the work as it can and brings the owner ideas, including ones from studying competitors. The owner decides everything with a large impact: product, features, money and direction.
>
> **"The owner"** in all rules, prompts and texts of the factory is the person this factory works for: they set the direction and approve. A program that writes code is always called an agent, and nobody else is called the owner. The rule tables and labels write the same person as `owner`. Who that is today, with the account and the language: [factory/decision/people.json](factory/decision/people.json); what happens with several people, and how to run your own copy: [factory/owners.md](factory/owners.md). Dated records (`docs/decisions`, `docs/proposals`, `docs/plans`, `docs/research`) keep the name of the person who decided.

A **dim software factory**: AI agents do the building, the owner decides at four gates (spec, architecture, acceptance, release). This repo holds everything factory-wide: principles, research, decisions, the pipeline definition and the factory's own code (dashboard). Each product lives in its own repo; the first one, used to try the factory out, is [pogodin/gym-tracker](https://github.com/pogodin/gym-tracker).

## Where things are

| Path | What it is |
|---|---|
| [docs/charter/project-charter.md](docs/charter/project-charter.md) | What the factory is, pipeline stages, open questions |
| [docs/charter/core-concepts.md](docs/charter/core-concepts.md) | Dim factory, spec as source of truth, checker vs doer, loops, Kaizen, safety, economics |
| [docs/plans/dim-forge-launch-plan.md](docs/plans/dim-forge-launch-plan.md) | Fast-track launch plan (Day 0 to MVP) |
| [docs/plans/2026-12-22-review-and-next-month.md](docs/plans/2026-12-22-review-and-next-month.md) | Current plan: review of the first three days, how we measure the factory, next week and month |
| [docs/design/factory-operating-model.md](docs/design/factory-operating-model.md) | How the factory is organised: parts, loops, spec flow, reliability, autonomy ladder, diagram rules (decision 0005) |
| [docs/design/product-testing-framework.md](docs/design/product-testing-framework.md) | How every product is tested: levels, tests proven on a broken app, who owns them, rollout, what stays manual |
| [docs/decisions/](docs/decisions/) | Numbered decision records (`NNNN-short-title.md`) |
| [docs/playbooks/](docs/playbooks/) | How-to logs of setups we did, with pitfalls, to repeat or share (e.g. self-merging PRs) |
| [docs/research/](docs/research/) | Background research notes |
| [docs/theses/](docs/theses/) | The owner's working theses, tested by research |
| [factory/lifecycle.md](factory/lifecycle.md) | **The standard for developing applications**: from a requirement to a release and after it, environments, versions, severity |
| [factory/pipeline.yaml](factory/pipeline.yaml) | Machine-readable pipeline: stages, gates, agents, checks |
| [factory/pipeline.md](factory/pipeline.md) | The same pipeline explained for humans |
| [factory/gates.md](factory/gates.md) | The four gates: labels, what the owner sees, how to approve or send back |
| [factory/autonomy.md](factory/autonomy.md) | Who decides what: critical decisions go to the owner, the rest the agents decide and report or decide silently; the six tests for "critical"; registry in `autonomy.yaml` |
| [factory/decision.md](factory/decision.md) | Who decides about a pull request: facts, a constitution, one table of rules, and its tests |
| [factory/owners.md](factory/owners.md) | Who the owner is, what happens when there are several, and how to run your own copy |
| [.claude/skills/working-with-code/](.claude/skills/working-with-code/SKILL.md) | Skill with the accepted rules for changing code; agents read it before the first commit |
| [factory/before-first-users.md](factory/before-first-users.md) | Checklist a product passes before people outside the project use it |
| [factory/memory.md](factory/memory.md) | Factory memory: lessons from products, the owner's weekly choice of which become practices, and the daily check that products follow the accepted ones |
| [factory/problems.md](factory/problems.md) | How problems are reported (`problem` issues), sorted and closed with a lesson |
| [factory/ideas.md](factory/ideas.md) | Idea bank: `idea` issues feeding the weekly direction card |
| [factory/scout.md](factory/scout.md) | Product scout: once a month reads competitors, reviews and forums and brings the owner scored proposals to pick from |
| [factory/digest.md](factory/digest.md) | Daily digest: five plain lines a day, published as a `digest` issue and shown on the dashboard |
| [factory/schedules.md](factory/schedules.md) | Scheduled jobs that GitHub skips are started again and named in the digest |
| [factory/attention.md](factory/attention.md) | The three labels that open every message to the owner: FYI, decision needed, must read (with check questions) |
| [factory/audit.md](factory/audit.md) | Weekly drift audit: a reader that cannot see the spec reads the code back into rules, and the differences are published as an issue |
| [factory/drills.md](factory/drills.md) | Fire drills: known defects are planted in a copy of a repo to measure whether the AI reviewer and the tests catch them |
| [factory/exam.md](factory/exam.md) | The factory's exam: six questions that say whether the factory works, and where each number on the dashboard comes from |
| [factory/spec-sync.md](factory/spec-sync.md) | How the whole spec (rules, documents, diagrams) is kept in step with the code: generate, link, execute, audit; checked by `factory/scripts/spec_generate.py` and `spec_sync.py` in CI |
| [factory/weekly.md](factory/weekly.md) | Weekly review with factory metrics, and the request to pick one of three bets for next week |
| [factory/labels.yaml](factory/labels.yaml) | GitHub labels used by the factory (synced by `factory/scripts/sync-labels.sh`) |
| [dashboard/](dashboard/) | Factory dashboard (React + TypeScript): project status page for the owner, built from `factory/status.json` |
| [factory/status.json](factory/status.json) | Project status shown on the dashboard (agents keep it current) |
| [ops/usage-log.md](ops/usage-log.md) | Subscription usage per work step, to judge which plan the factory needs |

Product-specific docs (requirements, specs, code review) live in the product repo, for example `gym-tracker/docs/product/` and `gym-tracker/spec/`.

## Conventions

- Documents and code in English.
- Changes land through pull requests. Gate PRs carry a `gate:*` label; the owner's approval is the decision.
- Decision records are append-only: supersede, do not rewrite.
