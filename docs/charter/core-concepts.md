# Factory: core concepts

Status: **draft for discussion**. Distils the research into the working model for Factory. Nothing here is final until the developer confirms it.
Last updated: 2026-12-19.
Sources: [charter](project-charter.md) · [thesis: spec as source of truth](../theses/spec-as-source-of-truth.md) · [research: dark factory landscape](../research/dark-factory-landscape.md) · [research: solo founders](../research/dark-factory-solopreneurs.md) · [research: spec as source of truth](../research/spec-as-source-of-truth.md)

## In one paragraph

Factory is a **dim factory**: one person directs a small fleet of AI agents. The person owns **what** gets built (the spec), **how it is shaped** (architecture), **whether it is right** (acceptance) and **when it ships** (production release). Agents do the building and most of the checking. The **spec, not the code, is the source of truth**, and the executable part of the spec doubles as the test suite. Every time something goes wrong in a repeatable way, the factory gets a new automated gate, so it improves with each product.

## Concept 1: Dim factory, not dark

**Agreed by the developer (2026-12-19):** the four human gates below.

A fully "dark" factory (no human writes or reads code) is mostly hype for real products: expensive, fragile, and it builds up code nobody understands. The working model at the end of 2026 is **dim**: build and verify run in the dark; a few high-value decisions stay lit.

| Stays lit (human gate) | Runs dark (agents + automated checks) |
|---|---|
| **Spec**: what to build and why | Implementation |
| **Architecture**: structure, stack, key boundaries | Unit, integration and property tests |
| **Acceptance**: does it do what was intended | Regression runs, lint, static analysis |
| **Production release** | Deploy to staging, smoke tests |

A step moves from "lit" to "dark" only when its automated check is **cheap, fast, hard to fake and immediate**. The lights go off loop by loop, never all at once.

## Concept 2: The spec is the source of truth

Following the developer's thesis: humans maintain the spec; AI translates spec → code and, to detect drift, code → spec. Code is a **derived artifact** that agents keep updated (full regeneration is not reliable yet).

The spec has five layers. Prose explains intent; executable layers carry precision.

| # | Layer | Form | Role | Owner |
|---|---|---|---|---|
| 1 | **Intent** | Short prose: problem, users, goals, non-goals | Why | the developer |
| 2 | **Rules** | Numbered business rules, limits, edge cases (each has an ID) | What, precisely | The developer + agent ("grilling": the agent interviews the developer) |
| 3 | **Scenarios** | Given/When/Then or tests-as-data, linked to rule IDs | Acceptance + regression tests | Spec repo; coding agents cannot edit |
| 4 | **Properties** | "For any…" invariants → property-based tests | Catch what examples miss | Agent drafts, human approves |
| 5 | **Formal** (optional) | TLA+ / Quint / Lean | Proof for critical cores (payments, auth, concurrency) | Only where risk justifies it |

Rules of thumb:
- **Executable beats prose.** The part of the spec a machine can run matters most.
- **Short and pruned.** Stale spec is a defect; markdown sprawl is a known failure mode.
- **Selective.** Full spec for features and API/schema changes; small fixes need only a rule and a scenario.
- Any behaviour in code without a rule ID is either a **missing spec item or a bug**.

## Concept 3: Separate the checker from the doer

Agents will "pass" a test by changing the test if they can. So:
- **Acceptance scenarios are hidden from coding agents** (holdout set, as at StrongDM). They live in a place coding agents can read results from but cannot edit.
- **Deterministic checks first.** AI judges flip verdicts on reruns; use them only for intent and judgment calls, never as the only gate.
- Checks run **outside the agent's reach** and leave an audit trail: what ran, what failed, what the agent tried.
- "Tests pass" is not "done": a daily **robot user** runs the app end to end like a real user.

## Concept 4: Small, isolated loops

- **One task per loop**, fresh context each run, notes written to disk (the "Ralph" pattern).
- **Each agent works in isolation**: its own clone or sandbox, so agents never collide.
- **Swim lanes by risk**: refactors run unattended, features get a plan discussion first, urgent fixes get close watch.
- **Plan before build**: time spent challenging the agent's plan is the cheapest quality there is.
- Start with **3–5 parallel agents**; add more only if review load stays manageable.

## Concept 5: Every recurring failure becomes a gate (Kaizen)

The factory improves itself:
- Keep a **Kaizen backlog** for the factory, separate from product backlogs.
- When the same mistake happens twice, add a **deterministic gate** (test, lint rule, hook), not another line in a prompt.
- Keep reusable agent instructions as **skills** and improve them from session logs.
- Expect the **first weeks to be mostly factory work**, not product features. That is by design.

## Concept 6: Safety by default

- **Agents never hold production credentials.** The human releases to production.
- **Feature flags** let agents merge often while the human controls who sees what.
- **Fakes of third-party services** (digital twins) so agents can test freely without touching real systems.
- **Production signals** (errors, user sessions) feed back automatically into fix tasks, then into the spec.

## Concept 7: Economics are a design constraint

- **Route models**: cheap models for routine loops, frontier models for hard decisions.
- **Token budget per task**, tracked per product from day one. Realistic solo range: about $2–5k a month; ~$20k a month was called unsustainable even by a funded founder.
- **Measure shipped value** (releases, user outcomes), not commits, lines of code or tokens.

## How the concepts map to the pipeline

| Pipeline stage ([charter §3](project-charter.md)) | Concepts in play |
|---|---|
| 1. Requirements & specs | Spec layers 1–3, grilling |
| 2. Creative experiments | Small loops, token budget, throwaway by default |
| 3. Approval gate | **Human gate: spec + architecture** |
| 4. Implementation | Isolated loops, model routing, plan before build |
| 5. Test assignment | Spec layers 3–4, checker separated from doer |
| 6. Test & regression | Deterministic gates, robot user, Kaizen |
| 7. Staging | Fakes of services, feature flags |
| 8. Production | **Human gate: acceptance + release**, no prod keys for agents, production signals back to stage 1 |

## Open questions

1. ~~Four human gates?~~ **Resolved (the developer, 2026-12-19):** agreed: spec, architecture, acceptance, production release.
2. Where does the spec live: same repository as the code (in a protected folder) or a separate spec repository?
3. Which format for scenarios: Gherkin, tests-as-data (YAML/JSON), or plain end-to-end test scripts?
4. What monthly token budget is acceptable for the gym app pilot?
5. First experiment: write the gym app spec in the five-layer format and measure how often agent-changed code still passes layers 3–4?
