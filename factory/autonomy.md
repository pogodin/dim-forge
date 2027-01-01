<!-- spec: covers=factory/autonomy.yaml -->
# Who decides what: the developer or the agents

Registry: [autonomy.yaml](autonomy.yaml). Decision: [0005, D2 and its amendment](../docs/decisions/0005-factory-operating-model.md). Design and diagram: [operating model, section 6.2](../docs/design/factory-operating-model.md#62-autonomy-ladder).

**The factory helps the developer as much as it can; it does not run on its own, and it does not ask them about small things** (the developer, 2026-12-22). Critical decisions are theirs. Everything else the agents decide themselves and tell them.

## Three levels

| Level | Who decides | What the developer sees | Does the work wait for them? |
|---|---|---|---|
| **owner** | the developer | A card on the dashboard with the options and a recommendation | Yes |
| **report** | The agent | One line in the daily digest, after the fact | No |
| **silent** | The agent | Nothing; it is in the history | No |

## What makes a decision critical

A decision goes to the developer when **any** of these is true. Otherwise the agent decides.

1. **It cannot be undone cheaply**: deleted data, a published release, a message sent outside.
2. **It costs money**: a paid service, a bigger plan.
3. **It changes the product**: where it goes, what it does, how its screens look. An interface change is impossible until they have looked at the before and after pictures and approved it ([ui-shots.md](ui-shots.md); the developer, 2026-12-22). For these the factory does the homework (competitors, problems, ideas, each with a source and an expected effect) and brings them a proposal.
4. **It changes how the system is built at the large scale**: a new service, a new storage, a new outside dependency.
5. **It touches security, access or secrets.**
6. **It changes the factory's own rules**: CI, the reviewer, the gates, this registry.

Examples of what is **not** critical and never waits for them: a clearer sentence in a spec rule that keeps its meaning, a free library inside an existing part, a bug fixed against the spec, a new test, a refactor, a diagram brought up to date.

## Who applies the rule

Three independent checks, so that no single agent decides for itself that its own change is small:

1. **The author** names the type of its change in the PR description and argues why.
2. **The independent AI reviewer** checks that claim against this registry and the change itself. If it sees a critical decision hiding inside a "small" change, it sends the PR to the developer.
3. **A fixed list of paths** (workflows, review rules, gates, the spec folder) always goes to the developer, whatever either AI thinks. The fire drills test this monthly ([drills.md](drills.md)).

## Rules

1. **The strictest level wins.** A change that touches several types is handled at the strictest one.
2. **In doubt, it is the developer's.** A decision that fits no type goes to them, and the agent proposes a new type in the same card.
3. **Reported decisions can be overturned.** A line in the digest is not a request. If the developer dislikes one, they say so; the agent undoes it, and that type moves to **owner** at once.
4. **An incident tightens.** When a `problem` is traced to a decision of some type, that type moves one level stricter in the same PR that fixes the problem.
5. **Loosening is their decision.** Moving a type to a looser level is always a card. Types marked fixed never move.
6. **The registry is protected.** Any change to `autonomy.yaml` is an owner decision.

## Current levels

Generated from `autonomy.yaml`:

<!-- generated:autonomy-table:start (do not edit; run factory/scripts/spec_generate.py) -->
- **owner**: the developer decides (a card, the work waits)
- **report**: The agent decides and tells the developer in the digest
- **silent**: The agent decides, nothing is reported

| Who decides | Type | What it covers | Can move |
|---|---|---|---|
| owner | `money` | New paid service, plan change, anything that raises monthly cost | no |
| owner | `security-access` | Secrets, tokens, permissions, who can see or do what | no |
| owner | `store-release` | Publishing to an app store or to real users | no |
| owner | `irreversible-data` | Data change that cannot be undone: destructive migration, deletion | no |
| owner | `direction` | Where the product goes: which bet to build next, which idea to take up, what to drop | no |
| owner | `spec-feature` | New or changed product behaviour (Feature lane) | no |
| owner | `ui-layout` | New screen or section, or a change to layout that the developer or users see | no |
| owner | `ui-wording` | Wording, colour or any other visible detail of a screen that the developer or users see | no |
| owner | `architecture` | New service, storage, external dependency, change in how parts talk or where data lives | no |
| owner | `review-rules` | The AI reviewer, review policy, gates, pipeline, this registry; CI changes that add power or weaken a check (factory/decision) | no |
| owner | `decision-record` | Recording or reversing a decision in docs/decisions/ | yes |
| owner | `dispute` | Author and reviewer did not agree after the allowed rounds | yes |
| report | `spec-clarify` | Tightening an ambiguous spec rule without changing its meaning (Clarify lane) | yes |
| report | `dependency-add` | New free, widely used library inside an existing component | yes |
| report | `factory-convention` | New factory convention that restricts nobody: a label, a template, a doc format | yes |
| report | `spec-fix-scenario` | New scenario for an existing rule (Fix lane) | yes |
| report | `implementation` | Building something already decided | yes |
| report | `problem-fix` | Fixing a product bug against the spec | yes |
| report | `diagram-update` | Updating a diagram to match a merged change | yes |
| silent | `refactor` | Code change with no behaviour change | yes |
| silent | `tests` | Adding or improving tests | yes |
| silent | `dependency-patch` | Patch-level dependency update | yes |
| silent | `status-update` | Status, usage log, typo and link fixes in docs | yes |
<!-- generated:autonomy-table:end -->

## What is live today

| Mechanism | Status |
|---|---|
| owner: card on the dashboard, signed approval, send-back | Live ([review policy](review-policy.md)) |
| silent and report: the reviewer approves, the PR merges without the developer | Live |
| report: a line in the daily digest | Live as "what merged"; the digest does not yet mark which lines were agent decisions they may want to overturn |
| What always goes to the developer, decided by what a change does ([decision mechanism](decision.md)) | Live in the reviewer workflow; tested by `factory/decision/` and the real-PR fire drill |
| A spec clarification that keeps the meaning (`spec-clarify`) | Registry says report, but **today it still goes to the developer**, because every change under `spec/` is on the fixed list. Relaxing that is a change to the review rules and would be its own card |
| The author naming the decision type in the PR description | Convention from this document on; the reviewer already judges the change itself |

The source of truth for what goes to the developer **today** is the table in [decision/policy.yaml](decision/policy.yaml), and for what only the reviewer can notice `.github/ai-review/reviewer-prompt.md`; this registry is what they are meant to follow.

## What was dropped

- **"Go ahead unless the developer objects within 24 hours"** (the old middle level). It mixed two things badly: a card that asked for their attention and a timer that did not wait for it. Small choices now simply are the agent's; critical ones simply wait.
- **Handing direction, features, layout or architecture over to agents** after a run of approvals. These stay with them.
