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

## Amendment, 2026-12-22: who decides what

Sergey clarified what he wants from D2, in two steps on the same day.

First: the factory is not meant to work by itself, now or later, and not to start a product from nothing. Decisions with high impact on the product, money, functionality and what he likes go through him. The factory thinks of ideas, looks at competitors and brings proposals; he gives the resolution.

Second, on the first version of this amendment: that must not mean he approves every small choice. He expects reasonable autonomy: the factory decides what is not critical by itself, and a mechanism separates the two.

- **Before:** four levels. Direction, product behaviour, layout and architecture were Sergey's "for now" and could be handed to agents after 10 clean approvals. A middle level let the agent go ahead if he did not object within 24 hours (never built; such choices waited for him instead). The text spoke of the lights going off loop by loop.
- **After:** three levels. **owner**: Sergey decides, the work waits. **report**: the agent decides and tells him in the digest. **silent**: the agent decides. Six tests say what is critical (hard to undo, money, the product and its direction, large technical choices, security, the factory's rules); the four product-shaping types are fixed with him. The former middle level's types (wording, a spec clarification that keeps the meaning, a free library, a factory convention) are now the agent's, reported. Three checks apply the split: the author names the type, the independent reviewer verifies it, protected paths always go to him.
- **Trade-offs:** a small visible choice (a wording, a library) is now made without him and he learns of it afterwards; if he dislikes it, undoing it costs rework. Wrong sorting is possible; the reviewer, the protected paths and the fire drills are the guard.
- **Alternatives:** 1. Everything visible goes to him (he rejected this: too many small questions). 2. Keep the 24-hour veto card (asks for his attention and then does not wait for it).
- **Not changed:** two-AI merge of routine work, the digest, the dashboard, the weekly direction card.

Third, later the same day, on the pull requests about before/after pictures: an interface change is impossible until a person has looked at the before and after pictures and approved it, and without pictures there is no review. So the type `ui-wording` moved from **report** to **owner**, fixed. This is narrower than the rejected "everything visible goes to him": libraries, clarified spec rules and conventions stay with the agents.
