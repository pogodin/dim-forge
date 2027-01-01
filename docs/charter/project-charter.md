# Factory: project charter

Status: the main goal below is **confirmed by the developer** (2026-12-22). The rest is a first draft for discussion.
Last updated: 2026-12-22.

> **Main goal (the developer, 22 December 2026).** Build a factory that is very good at producing products: any products, any startups. The gym app ([gym-tracker](https://github.com/pogodin/gym-tracker)) is a means to that end, not the goal. We build it to develop and test the factory. When the two compete, the factory comes first.
>
> **Who decides.** The factory does not run by itself. It does as much of the work as it can and brings the developer ideas, including ones from studying competitors. The developer decides everything with a large impact: product, features, money and direction.

## 1. What Factory is

Factory is a **reusable structure for building software products with AI agents**. The developer expects to build several startups in 2027. Instead of improvising the process each time, Factory defines one repeatable pipeline that every startup goes through: from an idea and its requirements, through experiments and approval, to implemented, tested code running in staging and then production.

Factory is the *process and tooling*, not any single product. Each startup is a **product line** that runs through the factory.

The project has three goals:
1. **Assemble** a product correctly: a clear path from requirements to production.
2. **Maintain** it: regressions are caught automatically and the product stays understandable.
3. **Extend** it: new features, and new startups, reuse the same pipeline, templates and agents.

## 2. Why "Factory"

The name comes from the idea of a **software factory**: many agents working in parallel, fed by a queue of work, passing through checks into production.

The stronger version, the **"Dark Factory"**, borrows from "lights-out" manufacturing: a plant so automated that nobody needs the lights on. In software it means specs go in and shipped code comes out, with no human writing or reading the code. StrongDM popularised this in early 2026.

**Honest assessment** (details and sources in [the research note](../research/dark-factory-landscape.md)):
- The core shift is real. Agents can now take a well-specified task to tested code, and the bottleneck has moved from writing code to **specifying and verifying** it.
- The fully dark version is mostly hype for a small team. It is expensive (StrongDM cites ~$1,000 of tokens per engineer per day), it builds up code nobody understands, and most practitioners now recommend a **"dim" factory**: humans at a few defined gates, automation everywhere else.

**Proposed stance:** Factory aims for a *dim* factory. Each step runs unattended only once its automated checks are trustworthy, and the "lights" go off loop by loop, not all at once.

The core working model behind this charter is in [core-concepts.md](core-concepts.md).

## 3. The pipeline

Each stage has a clear output that the next stage consumes. Gates are where something must pass before work moves on.

| # | Stage | What happens | Output | Who decides |
|---|-------|--------------|--------|-------------|
| 1 | **Requirements & specs** | Turn an idea into a problem statement, user stories and acceptance scenarios. | Spec document + acceptance scenarios | Agent drafts, the developer edits |
| 2 | **Creative experiments** | Explore options cheaply: prototypes, alternative designs, technical spikes, market tests. Throwaway by default. | Experiment reports with a recommendation | Agents run, results compared |
| 3 | **Approval gate** | Choose what goes forward. Only approved specs enter implementation. | Approved spec, prioritised backlog | **The developer (human gate)** |
| 4 | **Implementation** | Agents write code against the approved spec in small, reviewable tasks. | Code changes (pull requests) | Agents; automated checks |
| 5 | **Test assignment** | Each change gets tests: unit and integration tests written with the code, plus acceptance scenarios from stage 1 that coding agents cannot edit. | Tests linked to spec items | Agents; scenarios owned by spec |
| 6 | **Test execution & regression** | Every change runs the full suite, so new work does not break old behaviour. | Pass/fail report, regression record | Automated (CI) |
| 7 | **Deploy to staging** | Passing changes go to a staging environment that mirrors production. Smoke tests and scenario runs there. | Running staging build | Automated |
| 8 | **Deploy to production** | Release after staging is green, with a rollback plan. | Production release | **Human gate at first**, automated later if trust is earned |

Feedback loops: production issues and user feedback return to stage 1 as new requirements; failed experiments are recorded so they are not repeated.

### Principles across all stages
- **Specs are the source of truth.** Code is derived from them; if they disagree, fix the spec first.
- **Separate the checker from the doer.** Acceptance scenarios live outside the code that agents edit, so agents cannot "pass" by changing the test.
- **Small loops.** Short tasks with fast checks; long autonomous runs drift.
- **Humans stay on high-stakes areas:** product direction, architecture, security and auth, payments, and the production release.
- **Everything leaves a trail:** what was decided, what was checked, what failed, so any thread or agent can pick up the work later.

## 4. Proposed structure (to discuss)

A first idea for how the factory itself could be organised. To be refined once open questions below are answered.

- **Factory core** (shared by all startups): pipeline definitions, agent roles and prompts, spec and test templates, CI/CD templates, quality gates, cost tracking.
- **Product lines** (one per startup): each has its own specs, experiments, code repository, environments (staging, production) and decision log, all following the core templates.
- **Improving the factory:** lessons from each product line feed back into the core, so the second startup is faster than the first.

## 5. Open questions for the developer

These are not answered in this draft on purpose.

1. ~~**Autonomy level.**~~ Answered: dim factory with four human gates (spec, architecture, acceptance, production release). See [core-concepts.md](core-concepts.md).
2. **Tooling.** Which agents and tools do you want to build on (for example Claude Code, GitHub Actions, others)? Any you already use or want to avoid?
3. **Tech stack.** One default stack for all startups (language, framework, hosting/cloud), or chosen per startup?
4. **Repositories.** One monorepo for the factory plus all products, or a factory repo plus a separate repo per startup?
5. **Experiments.** What counts as an experiment for you: UI prototypes, technical spikes, landing pages to test demand, all of these?
6. **Budget.** Rough monthly budget for model tokens and infrastructure per startup?
7. ~~**First product.**~~ Answered: the gym workout app is the pilot, a means to develop the factory. See [decision 0001](../decisions/0001-pilot-product-gym-app.md).
8. **Team.** Is it just you plus agents, or will other people (co-founders, contractors) join some stages?
9. **Timeline.** When in 2027 should the factory be usable for the first product?

## 6. Next steps (proposed)

1. The developer reviews this draft and answers the open questions.
2. Turn the pipeline into a concrete design: agent roles, templates, repository layout.
3. Pilot the factory on the gym app ([requirements](https://github.com/pogodin/gym-tracker/blob/main/docs/product/product-requirements.md)) to test the loop end to end.
