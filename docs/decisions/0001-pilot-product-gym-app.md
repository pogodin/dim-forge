# Decision 0001: Use the gym workout app as the Factory pilot

Status: **accepted** (Sergey, 2026-12-19)
Related: [project charter](../charter/project-charter.md), [gym app requirements](https://github.com/pogodin/gym-tracker/blob/master/docs/product/product-requirements.md)

## Context

Factory is a reusable pipeline for building startups with AI agents (see the charter). Before using it on real startups in 2027, we need to run it end to end on a small, real product to learn how it actually works: where agents do well, where human gates are needed, what breaks.

## Decision

The first product line through the Factory is a **mobile app for tracking gym workouts**, with an **AI assistant that lets users reshape the app's interface by asking in plain language**.

Why this app:
- **Sergey already has early groundwork** for it, so we start from something real rather than a toy.
- **Small, well-understood core** (logging exercises, weights, reps, sets). Easy to write clear specs and acceptance scenarios for.
- **One genuinely new, creative part**: the AI-adaptable interface. This exercises the "creative experiments" stage of the pipeline, not only routine implementation.
- **Real users are possible**: people in the gym, so later stages (staging, production, feedback loop) can be tested for real.

## What the pilot should teach us

The pilot is as much about the factory as about the app. For each pipeline stage we want to learn:
1. **Requirements & specs:** can agents turn Sergey's ideas into usable specs and acceptance scenarios?
2. **Experiments:** how do we run and compare cheap prototypes (especially for the AI-adaptable UI)?
3. **Approval gate:** what does Sergey actually need to see to approve something?
4. **Implementation:** how big can an agent task be before quality drops?
5. **Tests & regression:** do agent-written tests catch real regressions? Do the holdout scenarios work?
6. **Staging & production:** what does deploying a mobile app (app stores, test builds) look like in this pipeline?
7. **Cost & time:** token and infrastructure spend, and calendar time per feature.

Lessons go back into the factory core (see charter, section 4).

## Success criteria (draft, to confirm)

- At least one feature goes through **all eight pipeline stages**, from spec to production.
- A deliberately introduced regression is **caught automatically** before staging.
- We have a written list of **lessons and changes** to the factory process.

## Consequences

- Open question 7 in the charter ("First product") is answered.
- Gym app requirements live in [gym-tracker docs/product/](https://github.com/pogodin/gym-tracker/blob/master/docs/product/) and grow over time.
- Some charter questions (tech stack, repositories) will now be answered concretely for this app first.
