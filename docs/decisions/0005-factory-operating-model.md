# Decision 0005: Factory operating model

Status: **accepted** (Sergey approved all five choices on the dashboard, dim-forge#15, 2026-12-21).
Design: [factory operating model](../design/factory-operating-model.md) (with diagrams).
Related: [0004 autonomous merge](0004-autonomous-merge.md), [core concepts](../charter/core-concepts.md), [pipeline](../../factory/pipeline.md).

## Context

After two days the factory has a working build line: spec gate, builders, CI, an AI reviewer that merges on consensus, and a dashboard with decision cards. Sergey asked how the factory should be organised as a whole: its parts, how it works, reliability, creativity, direction, finding problems, scenarios and specs, minimum human work with full awareness, and diagrams for both the app and the factory.

The design document answers in full. This record lists the five choices in it that change direction. Sergey accepted all five.

## D1. Two lines with separate sessions

- **Before:** threads are created per task; factory and app work mix.
- **After:** a standing *factory line* (dim-forge) and a *product line* per app, each with its own long-lived thread. Independent checkers share context with neither. Lines talk through the repos: the factory publishes a kit, products raise `kaizen` issues.
- **Why:** different projects with different customers; factory work stops being displaced by product urgency; a second product plugs in the same way.
- **Trade-offs:** more threads to follow (the dashboard stays the single place to look); some coordination overhead through issues; risk that the factory line builds things no product needs, limited by requiring a product-side issue behind each factory change.
- **Alternatives:** one session for everything; an orchestration framework.

## D2. Autonomy ladder with veto by default

- **Before:** a decision either goes to Sergey and waits, or does not go to him at all.
- **After:** four levels per decision type. L0 Sergey decides. L1 agent decides, Sergey gets a card with a default and 24 hours to veto. L2 agent decides, reported in the digest. L3 silent. Types are promoted after 10 clean decisions (by a card) and demoted after an incident. Money, security, releases, irreversible data changes and review rules stay L0.
- **Why:** removes waiting on reversible decisions; makes "lights go off loop by loop" explicit and reversible; cards concentrate on what really needs him.
- **Trade-offs:** a wrong L1 decision may be built before he sees it (only reversible ones qualify, so the cost is rework); needs a registry (`factory/autonomy.yaml`) and a timer; classification mistakes are possible, so the reviewer double-checks the level.
- **Alternatives:** keep the binary rule; go fully dark.

## D3. Spec pipeline with an independent critic and lanes

- **Before:** an agent writes the spec, Sergey approves every change to `spec/`.
- **After:** interviewer, spec writer, scenario writer, then an independent spec critic and a mechanical `spec-lint` before Sergey sees a card. Scenarios come from rules, from the critic's attacks and from every real bug. Four lanes (Fix, Clarify, Feature, Foundation); Fix and Clarify do not need a card (Clarify is L1: veto by default).
- **Why:** Sergey sees only clean specs and only real behaviour changes; scenarios cover more than the author imagined; the spec stays the source of truth through traceability and a weekly drift audit.
- **Trade-offs:** more agent steps and tokens per spec change; a "clarification" could hide a real behaviour change, mitigated by the critic, the reviewer and the veto window; some scenarios become holdout, so builders get less information when they fail.
- **Alternatives:** keep every spec change on a card; separate spec repo; Gherkin everywhere.

## D4. Three channels to Sergey: cards, digest, dashboard

- **Before:** cards and a status page; progress also arrives through chat threads.
- **After:** cards for decisions (at most 3 a day), a daily 5-line digest and a weekly one-page review with diagram changes, and the dashboard for everything else, including a Map of diagrams and factory metrics. Weekly, a direction card offers 3 bets with one recommended.
- **Why:** he knows what is happening to the app without reading PRs or threads; direction is chosen on evidence, on a rhythm, in a minute.
- **Trade-offs:** a daily cap can delay a low-priority decision; digests cost tokens daily; 3 bets may narrow options too early, so the idea bank stays open and he can always add his own.
- **Alternatives:** dashboard only (pull); chat summaries per thread.

## D5. Diagrams as code, generated or guarded

- **Before:** a few hand-made images, no rule for keeping them current.
- **After:** Mermaid diagrams in Markdown next to what they describe. A standard set for the factory and for each app. Diagrams are generated from source files where possible; hand-written ones declare the paths they cover and CI plus the reviewer guard them. Structural decisions carry a before/after diagram pair. The dashboard gets a Map section.
- **Why:** diagrams change in the same PR as the code, are visible in diffs, and agents can maintain them; Sergey can see the factory and the app at any time and trust the picture.
- **Trade-offs:** Mermaid's automatic layout is less tidy than a hand-drawn picture (one or two hand-drawn "poster" diagrams per repo are allowed); guard checks add a little friction to PRs; generators are code to maintain.
- **Alternatives:** Figma or draw.io drawn by hand; generated images only; no standard set.

## Consequences

- The rollout order is in the design document, section 13. Each step is a separate small PR.
- `factory/pipeline.yaml`, `factory/gates.md` and `factory/review-policy.md` are **not** changed by this record. They change in the rollout PRs, each of which is escalated on its own.
- Token use grows (critic, digests, audits, drills). Cheaper models take routine roles; the usage log shows whether the Pro plan still fits.

## Amendment, 2026-12-22: the factory helps, it does not run on its own

Sergey clarified what he wants from D2. The factory is not meant to work by itself, now or later, and not to start a product from nothing. He is present. Decisions with high impact on the product, money, functionality and what he likes go through him. The factory's job there is to think of ideas, look at competitors and bring proposals; he gives the resolution.

- **Before:** direction, product behaviour, layout and architecture were at L0 "for now" and could be promoted after 10 clean decisions. The text spoke of the lights going off loop by loop.
- **After:** those four types are fixed at L0 with money, security, releases, irreversible data and the review rules. Promotion applies only to routine, reversible types. The planned rule "the agent goes ahead with a small reversible choice if Sergey does not object within 24 hours" stays unbuilt: silence is never consent. It is built only if he asks for it.
- **Trade-offs:** more cards for him than the original ladder would have produced over time. That is the point: these are the decisions he wants.
- **Not changed:** two-AI merge of routine work, the digest, the dashboard, the weekly direction card (it already asks him to choose).

