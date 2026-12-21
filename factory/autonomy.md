<!-- spec: covers=factory/autonomy.yaml -->
# Autonomy ladder: who decides what

Registry: [autonomy.yaml](autonomy.yaml). Decision: [0005, D2](../docs/decisions/0005-factory-operating-model.md). Design and diagram: [operating model, section 6.2](../docs/design/factory-operating-model.md#62-autonomy-ladder).

Every decision the factory makes has a **type**, and every type has a **level**:

| Level | Who decides | What Sergey sees | Does work wait? |
|---|---|---|---|
| **L0** | Sergey | A card on the dashboard | Yes |
| **L1** | The agent, Sergey can veto | A card with the agent's choice as default | No: proceeds after 24 hours without a veto |
| **L2** | The agent | A line in the digest | No |
| **L3** | The agent | Nothing (it is in the history) | No |

## Rules

1. **The highest level wins.** A change that touches several types is handled at the strictest one (L0 is stricter than L1, and so on).
2. **Unknown means L0.** A decision that fits no type goes to Sergey, and the agent proposes a new type in the same card.
3. **Irreversible means L0.** If a change cannot be undone cheaply, it is L0 whatever its type says.
4. **Fixed types never move.** Money, security and access, store releases, irreversible data changes and the review rules stay at L0.
5. **Promotion is a card.** When a type has been approved unchanged 10 times in a row, the weekly review proposes moving it one level up. Sergey decides.
6. **Demotion is automatic.** When a `problem` is traced to a decision of some type, that type moves one level down in the same PR that fixes the problem.
7. **The registry is protected.** Any change to `autonomy.yaml` is an L0 decision. The reviewer escalates it as a factory-rules change; adding the path to the reviewer's deterministic `ALWAYS_ESCALATE` list is requested from the thread that owns the reviewer.

## Current levels

Generated from `autonomy.yaml`:

<!-- generated:autonomy-table:start (do not edit; run factory/scripts/spec_generate.py) -->
- **L0**: Sergey decides (card, work waits)
- **L1**: Agent decides, Sergey can veto
- **L2**: Agent decides, reported in the digest
- **L3**: Silent

| Level | Type | What it covers | Can be promoted |
|---|---|---|---|
| L0 | `money` | New paid service, plan change, anything that raises monthly cost | no |
| L0 | `security-access` | Secrets, tokens, permissions, who can see or do what | no |
| L0 | `store-release` | Publishing to an app store or to real users | no |
| L0 | `irreversible-data` | Data change that cannot be undone: destructive migration, deletion | no |
| L0 | `review-rules` | CI, the AI reviewer, review policy, gates, pipeline, this registry | no |
| L0 | `architecture` | New service, storage, external dependency, change in how parts talk or where data lives | yes |
| L0 | `spec-feature` | New or changed product behaviour (Feature lane) | yes |
| L0 | `ui-layout` | New screen or section, or a change to layout that Sergey or users see | yes |
| L0 | `direction` | Which bet to build next | yes |
| L0 | `decision-record` | Recording or reversing a decision in docs/decisions/ | yes |
| L0 | `dispute` | Author and reviewer did not agree after the allowed rounds | yes |
| L1 | `spec-clarify` | Tightening an ambiguous spec rule without changing its meaning (Clarify lane) | yes |
| L1 | `ui-wording` | Wording of a label, message or section that Sergey or users see | yes |
| L1 | `dependency-add` | New free, widely used library inside an existing component | yes |
| L1 | `factory-convention` | New factory convention that restricts nobody: a label, a template, a doc format | yes |
| L2 | `spec-fix-scenario` | New scenario for an existing rule (Fix lane) | yes |
| L2 | `implementation` | Building something already decided | yes |
| L2 | `problem-fix` | Fixing a product bug against the spec | yes |
| L2 | `diagram-update` | Updating a diagram to match a merged change | yes |
| L3 | `refactor` | Code change with no behaviour change | yes |
| L3 | `tests` | Adding or improving tests | yes |
| L3 | `dependency-patch` | Patch-level dependency update | yes |
| L3 | `status-update` | Status, usage log, typo and link fixes in docs | yes |
<!-- generated:autonomy-table:end -->

## What is live today

| Mechanism | Status |
|---|---|
| L0 cards (reviewer escalates, dashboard button, signed approval) | Live ([review policy](review-policy.md)) |
| L3 (reviewer approves, PR merges) | Live |
| L2 (reported in the digest) | Merges like L3 today; becomes visible when the daily digest ships |
| L1 (veto window) | **Not live.** Needs a timer in the review workflow and a card type with a default. Until then `l1_active: false` and L1 types are handled as L0. |
| Counting clean decisions for promotion | Not live. Planned with the weekly review. |

The reviewer's escalation rules in `.github/ai-review/reviewer-prompt.md` remain the source of truth for what is escalated **today**. This registry states where each type should be and will drive the reviewer once L1 ships; that change will be its own escalated PR.
