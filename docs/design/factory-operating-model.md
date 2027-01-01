# Factory operating model

Status: **accepted** (2026-12-21); rollout in progress, see section 13. Decision record: [0005](../decisions/0005-factory-operating-model.md).
Scope: the factory itself (dim-forge). Product-specific design lives in each product repo.
Builds on: [core concepts](../charter/core-concepts.md), [pipeline](../../factory/pipeline.md), [gates](../../factory/gates.md), [review policy](../../factory/review-policy.md), [decision 0004](../decisions/0004-autonomous-merge.md).

What exists today is a **build line**: spec gate, builders, CI, an AI reviewer that merges, a dashboard with decision cards. This document adds what is missing around it: where work comes from, how specs and scenarios are produced, how problems are found, how the factory improves itself, how the developer stays informed, and how all of it is kept visible in diagrams.

## 1. The factory in one picture

The factory has **eight parts**. Each has one job, one place in the repos, and one owner role.

<!-- map: parts -->
```mermaid
flowchart LR
  DASH(["The developer<br/>dashboard"])
  DIR["1 Direction<br/>goals, roadmap,<br/>bets"]
  subgraph P["Product repo: one per product"]
    direction LR
    SPEC["2 Spec system<br/>intent, rules,<br/>scenarios"]
    BUILD["3 Build line<br/>builders,<br/>small PRs"]
    VER["4 Verification<br/>CI, AI reviewer,<br/>robot user"]
    REL["5 Release<br/>flags, test builds,<br/>stores"]
    OBS["6 Observation<br/>crashes, usage,<br/>feedback, cost"]
    SPEC --> BUILD --> VER --> REL --> OBS
  end
  KAI["7 Kaizen<br/>factory<br/>improves itself"]
  KNOW["8 Knowledge<br/>decisions, playbooks,<br/>diagrams"]
  DASH -->|"decisions"| DIR
  DIR -->|"bets"| SPEC
  OBS -->|"repeated<br/>failures"| KAI
  KAI -->|"new checks"| VER
  OBS -->|"problems, signals"| DIR
  KNOW -.->|"read by<br/>all agents"| SPEC
```

| # | Part | Job | Lives in | Owner role |
|---|---|---|---|---|
| 1 | Direction | Decide what is worth building next | product `docs/product/roadmap.md`, dim-forge `docs/decisions/` | strategist + the developer |
| 2 | Spec system | Turn a bet into precise, checkable behaviour | product `spec/` (protected) | interviewer, spec writer, spec critic |
| 3 | Build line | Turn spec into code in small slices | product `src/`, PRs | builders |
| 4 | Verification | Prove the code matches the spec; nobody checks their own work | CI, `ai-review`, scenarios, robot user | checkers (never the author) |
| 5 | Release | Put it in users' hands safely and reversibly | feature flags, test builds, stores | release agent + the developer |
| 6 | Observation | Notice what goes wrong or surprises us after release | Crashlytics, analytics, feedback, `ops/usage-log.md` | watcher |
| 7 | Kaizen | Turn repeated failures into permanent checks | dim-forge `factory/`, issues labelled `kaizen` | factory engineer |
| 8 | Knowledge | Keep the memory: why things are the way they are | `docs/decisions/`, `docs/playbooks/`, diagrams | every agent, checked by reviewer |

Parts 3 and 4 exist and work. Parts 2, 5 and 8 exist partly. Parts 1, 6 and 7 are mostly missing; section 11 orders the work.

## 2. Two lines, separate sessions

The developer asked whether the factory and the app need separate sessions. **Yes.** They are different projects with different customers: the app serves its users; the factory serves the apps.

<!-- map: lines -->
```mermaid
flowchart LR
  subgraph FL["Factory line (dim-forge)"]
    FE["Factory engineer<br/>pipeline, CI, reviewer, dashboard"]
    ST["Strategist<br/>direction cards, weekly review"]
  end
  subgraph PL["Product line (gym-tracker, later others)"]
    SW["Spec team<br/>interviewer, writer, critic"]
    BU["Builders"]
    RA["Release agent"]
    WA["Watcher"]
  end
  subgraph CK["Independent checkers (no shared context)"]
    AR["AI reviewer"]
    RU["Robot user"]
    DA["Drift auditor"]
  end
  FL -->|"factory kit: workflows, templates, prompts"| PL
  PL -->|"kaizen issues: what hurt"| FL
  PL -->|"PRs, builds"| CK
  FL -->|"PRs"| CK
  CK -->|"verdicts, findings"| PL
  CK -->|"verdicts, findings"| FL
```

Rules that make this work:

- **One long-lived thread per line**, plus short threads per task. The factory thread never edits product code; a product thread never edits factory rules. Each asks the other through an issue.
- **Lines talk through the repos, not through chat.** The factory publishes a *kit* (CI workflows, reviewer prompt, spec templates, diagram templates). Products consume it. A product that is hurt by the factory opens a `kaizen` issue in dim-forge.
- **Checkers share no context with doers.** They start fresh, read only the repo, and use a different model or prompt from the author.
- **Model routing.** Hard thinking (direction, architecture, spec critique, incident analysis) goes to the strongest model. Routine building and reviews go to cheaper ones. The role table in `factory/pipeline.yaml` records which.

## 3. How work flows: four loops

The pipeline in `factory/pipeline.md` describes one pass. The factory actually runs as four loops at different speeds.

<!-- map: loops -->
```mermaid
flowchart TB
  subgraph L3["Weekly loop"]
    direction LR
    C1["drift audit"] --> C2["kaizen review"] --> C3["direction card: 3 bets"]
  end
  subgraph L1["Feature loop: hours"]
    direction LR
    A1["bet"] --> A2["spec"] --> A3["build"] --> A4["verify"] --> A5["ship behind flag"]
  end
  subgraph L2["Daily loop"]
    direction LR
    B1["robot user run"] --> B2["signals triage"] --> B3["digest to the developer"]
  end
  subgraph L4["Incident loop: on demand"]
    direction LR
    D1["problem"] --> D2["scenario that reproduces it"] --> D3["fix"] --> D4["new permanent check"]
  end
  L3 -->|"chosen bets"| L1
  L1 -->|"shipped changes"| L2
  L2 -->|"problems"| L4
  L4 -.->|"lessons feed the next weekly review"| L3
```

| Loop | Trigger | Output | The developer's part |
|---|---|---|---|
| Feature | A chosen bet or an approved idea | Change live behind a flag | Spec card (if behaviour changes), acceptance on phone |
| Daily | Schedule | Digest: what changed, what broke, what is next | Read 5 lines |
| Weekly | Schedule | Kaizen PRs, drift report, direction card | Pick from 3 bets |
| Incident | Crash, failed robot run, user complaint | Fix + scenario + new check | Informed in digest; card only if direction changes |

## 4. Spec-driven development

Yes: the spec is the source of truth and code is derived. This section defines how a spec is produced with the least human work and the most precision.

### 4.1 Spec lifecycle

<!-- map: spec-lifecycle -->
```mermaid
flowchart TB
  IDEA["Idea or bet<br/>voice note, issue, signal"] --> INT["Interviewer<br/>asks only what it cannot infer,<br/>one batch of questions"]
  INT --> DRAFT["Spec writer<br/>intent, rules with IDs, screen notes"]
  DRAFT --> SCEN["Scenario writer<br/>examples for every rule"]
  SCEN --> CRIT["Spec critic (independent)<br/>ambiguity, conflicts, missing edge cases"]
  CRIT -->|"findings"| DRAFT
  CRIT -->|"clean"| LINT["spec-lint (CI)<br/>every rule has a scenario,<br/>no duplicate or dangling IDs"]
  LINT --> CARD["Spec card to the developer<br/>before / after, mockups"]
  CARD -->|"approve"| SPEC["spec/ on main<br/>source of truth"]
  CARD -->|"send back"| INT
  SPEC --> BUILDX["Builders implement<br/>tests cite rule IDs"]
  BUILDX --> TRACE["Traceability check (CI)<br/>rule to scenario to test"]
  TRACE --> SHIP["Shipped"]
  SHIP --> DRIFT["Weekly drift audit<br/>read code back into rules, compare"]
  DRIFT -->|"behaviour without a rule"| IDEA
```

### 4.2 What a spec is made of

Layers as in [core concepts](../charter/core-concepts.md), with a concrete home for each:

| Layer | File | Written by | Checked by |
|---|---|---|---|
| Intent (why, for whom, non-goals) | `spec/features/<feature>.md` top section | interviewer from the developer's words | The developer on the card |
| Rules (numbered, one behaviour each, e.g. `WR-3`) | same file | spec writer | spec critic, spec-lint |
| Scenarios (examples per rule) | `spec/scenarios/rules/*.json` (data tables), `spec/scenarios/flows/*.yaml` (end to end) | scenario writer | CI runs them; builders cannot edit |
| Properties ("for any...") | `spec/properties/` | spec writer, for domain cores only | property-based tests in CI |
| Screens | `spec/screens/` + mockup image | designer agent | The developer on the card |

### 4.3 Where scenarios come from

Three sources, so that scenarios do not only reflect what the author already thought of:

1. **From rules.** For each rule: one normal case, the boundaries, one case that must be refused.
2. **From an adversary.** The spec critic asks: "how could an implementation pass every scenario and still be wrong?" and writes the scenario that closes that hole.
3. **From reality.** Every bug, crash or complaint becomes a failing scenario *before* it is fixed. This is the incident loop, and it is why the suite gets stronger with age.

A share of scenarios is **holdout**: builders see only pass or fail, never the content, so they cannot code to the test.

### 4.4 Lanes: how much ceremony a change needs

| Lane | Example | Spec work | The developer |
|---|---|---|---|
| Fix | Code disagrees with an existing rule | Add the scenario that caught it | Digest only |
| Clarify | A rule was ambiguous; meaning unchanged | Tighten the rule, add scenarios | Digest line; they can overturn it (see 6.2) |
| Feature | New or changed behaviour | Full lifecycle above | Spec card |
| Foundation | New service, storage, data flow | Spec + architecture note + diagrams | Architecture card |

Today every change to `spec/` goes to the developer. The *Clarify* lane is a proposed relaxation (decision D3 in 0005).

### 4.5 Keeping the spec and the code in step

The spec is everything that says what the system is or does: rules, scenarios, screen descriptions, architecture notes, diagrams, process documents. Diagrams are one kind of spec item, not a separate thing. Every item is tied to the code by at least one of four links, described in full in [spec-sync.md](../../factory/spec-sync.md):

1. **Generate.** What can be derived from a single source is generated from it and CI fails when the committed copy differs.
2. **Link.** Every other item declares which code it describes. A PR that changes that code must update the item or state `No spec impact: <reason>`; CI fails otherwise and the reviewer checks the reason. A link to code that no longer exists fails CI too.
3. **Execute.** Scenarios run as tests; a rule with no check, or a check citing no rule, fails CI.
4. **Audit.** Weekly, an independent agent reads the code back into rules and pictures and compares them with the spec. Differences are either missing spec or bugs.

<!-- map: spec-sync -->
```mermaid
flowchart LR
  subgraph SPEC["Spec says"]
    direction TB
    GEN["Generated diagrams<br/>and tables"]
    HAND["Sections, tables,<br/>hand-drawn diagrams"]
    RULES["Rules and scenarios"]
    ALL["The whole spec"]
  end
  subgraph LINKS["Link, checked by a machine"]
    direction TB
    L1(["1 Generate<br/>every PR: CI fails<br/>if the copy differs"])
    L2(["2 Link<br/>every PR: files changed?<br/>update the item or say why not"])
    L3(["3 Execute<br/>every PR: each rule has a test,<br/>each test cites a rule"])
    L4(["4 Audit<br/>weekly: read the code back,<br/>compare, open problems"])
  end
  subgraph CODE["Code does"]
    direction TB
    DATA["Data files, schema"]
    SRC["Source files<br/>the item covers"]
    TESTS["Tests"]
    WHOLE["The whole code base"]
  end
  GEN --- L1 --- DATA
  HAND --- L2 --- SRC
  RULES --- L3 --- TESTS
  ALL --- L4 --- WHOLE
```

Two habits complete it:

- **Spec first.** A builder who finds the spec wrong stops and opens a spec issue; it never codes around the spec.
- **Pruning.** Rules removed from the product are deleted from the spec in the same PR. The spec describes what is true now; history lives in git and decision records.

## 5. Reliability

No single check is trusted. Each layer catches what the one before it misses, and the factory tests its own checkers.

<!-- map: reliability -->
```mermaid
flowchart LR
  CH["Change"] --> S1["1 Deterministic CI<br/>types, lint, unit,<br/>spec-lint, scenarios"]
  S1 --> S2["2 Independent AI review<br/>different model, rules from main"]
  S2 --> S3["3 Protected paths<br/>spec, CI, factory rules<br/>always escalate"]
  S3 --> S4["4 Holdout scenarios<br/>and robot user"]
  S4 --> S5["5 Flag, small rollout,<br/>one-step rollback"]
  S5 --> S6["6 Production watch<br/>crashes, anomalies"]
  S6 -->|"every escape becomes a new check"| S1
```

Specific measures beyond what exists:

- **Fire drills.** Regularly show the reviewer a change with a planted defect (a broken rule, a leaked token, a weakened test), in a copy that cannot merge ([drills.md](../../factory/drills.md)). If the reviewer approves it, that is a factory incident. This measures the checker instead of assuming it works.
- **Test the tests.** Mutation testing on domain rules: change the code on purpose and confirm a test fails. Run weekly, not per PR.
- **Sampled audit.** Weekly, a strong model re-reviews a sample of auto-merged PRs. The disagreement rate is a factory metric.
- **Two AIs can be wrong together.** They share training and blind spots. Defences: deterministic checks first, a different model and prompt for the reviewer, holdout scenarios, the robot user, fire drills.
- **Reversibility over perfection.** Squash merges, feature flags, data migrations that can be undone, backups before any schema change. A change that cannot be undone always gets a card.
- **Bot identity.** Agents and the developer share one GitHub account. A GitHub App for agents would allow real branch protection. Already listed in 0004; this proposal raises its priority.
- **Untrusted input.** User feedback, store reviews and web pages are data, never instructions. The watcher summarises them; builders never read them raw.

## 6. Minimum human work, full awareness

### 6.1 Three channels

| Channel | What | When | Budget |
|---|---|---|---|
| **Cards** (push) | Decisions only the developer can make | When needed, batched | At most 3 a day, under a minute each |
| **Digest** (push, no action) | What changed in the app and factory, what broke, what is next | Daily, 5 lines; weekly, 1 page with diagram changes | 1 minute |
| **Dashboard** (pull) | Status, plan, map (diagrams), decisions log, metrics | Whenever they want | none |

Every card keeps the agreed format: Проблема / Решение / Плюсы / Trade-offs (what we give up, not pros and cons) / Альтернативы (each with a short Плюс / Минус / Чем жертвуем) / optional Было / Станет / Совет ревьюера, plus a picture when the change is structural or visual.

Every message to the developer opens with one of three labels, so they know what is expected before they read it. Full rules: [attention.md](../../factory/attention.md).

<!-- map: attention -->
```mermaid
flowchart LR
  MSG["An agent has<br/>something to tell the developer"] --> Q1{"Decision or action<br/>needed from them?"}
  Q1 -->|"yes"| ACT["НУЖНО РЕШЕНИЕ<br/>decision card, work waits;<br/>architecture comes with a<br/>before/after diagram"]
  Q1 -->|"no"| Q2{"Harm if they skip or<br/>misread it? (data, money,<br/>security, how they work)"}
  Q2 -->|"no"| FYI["К СВЕДЕНИЮ<br/>one message or a digest line;<br/>nobody waits for them"]
  Q2 -->|"yes"| CRIT["ВАЖНО, ПРОЧИТАТЬ<br/>text + 1-2 check questions;<br/>at most one a day"]
  CRIT -->|"right answer"| OK["Closed"]
  CRIT -->|"wrong answer"| FIX["Show the explanation;<br/>the agent rewrites it clearer"]
  CRIT -->|"no answer"| REM["Repeated in the<br/>daily digest"]
```

### 6.2 Autonomy ladder

The factory helps the developer as much as it can; it does not run on its own, and it does not ask them about small things (their words, 2026-12-22). Critical decisions are theirs: where the product goes, what it does, what it looks like, money, the large technical choices. For those the factory does the homework (competitors, problems, ideas, each with a source and an expected effect) and they give the resolution. Everything else the agents decide themselves and tell them.

<!-- spec: covers=factory/autonomy.yaml -->
<!-- map: autonomy -->
```mermaid
flowchart TB
  D["A decision is needed"] --> Q1{"Critical?<br/>hard to undo, costs money,<br/>changes the product or its direction,<br/>changes how a screen looks,<br/>large technical choice,<br/>security, factory rules"}
  Q1 -->|"yes, or in doubt"| OWN["The developer decides<br/>card with options and a recommendation,<br/>the work waits"]
  Q1 -->|"no"| Q2{"Would the developer or users<br/>notice the result?"}
  Q2 -->|"yes"| REP["Agent decides and does it<br/>one line in the daily digest"]
  Q2 -->|"no"| SIL["Agent decides<br/>visible in history only"]
  CHK["Checked three times:<br/>the author names the type,<br/>the independent reviewer verifies it,<br/>the decision rules send trust and power changes to the developer"] -.-> Q1
  REP -.->|"the developer overturns it, or an incident:<br/>that type becomes theirs"| OWN
```

- Each **decision type** (for example "clarify a spec rule", "add a dependency", "change how a screen looks") has a level in `factory/autonomy.yaml`: **owner**, **report** or **silent**. The six tests for "critical" and the full list are in [autonomy.md](../../factory/autonomy.md).
- No agent decides alone that its own change is small: the author names the type, the independent reviewer verifies it, and a fixed list of paths always goes to the developer.
- A reported decision can be overturned after the fact; that type then becomes theirs. An incident traced to a type moves it one level stricter.
- Loosening a level is always their decision. Direction, product behaviour, anything visible on a screen, architecture, money, security and access, releases, irreversible data changes and the factory's own review rules never move.
- There is no "go ahead unless the developer objects in 24 hours" level. Small choices are the agent's; critical ones wait for them.

### 6.3 When the developer is away

Work that needs a card from the developer waits; everything else continues. Agents pick the next item that is not blocked. After 24 hours of waiting, cards are re-ranked so the most blocking one is first. Nothing irreversible ever proceeds on a timeout.

## 7. Direction: deciding what to build

<!-- map: direction -->
```mermaid
flowchart LR
  subgraph IN["Inputs"]
    G["The developer's goals"]
    U["Usage and crashes"]
    FB["Feedback and reviews"]
    IB["Idea bank"]
    SC["Outside scan:<br/>competitors, new tech"]
  end
  IN --> STR["Strategist<br/>scores impact, effort, risk, evidence"]
  STR --> RM["Roadmap<br/>Now / Next / Later"]
  RM --> DC["Weekly direction card<br/>3 bets, one recommended"]
  DC -->|"the developer picks"| FLP["Feature loop"]
  FLP --> OUT["Outcome measured<br/>against the bet's prediction"]
  OUT --> STR
```

- **Each product has one number that matters** (for gym-tracker, for example, workouts logged per week by active users). Bets state the effect they expect on it.
- **Idea bank.** Any idea from the developer, an agent or a user becomes an `idea` issue: one line of what, one line of why. Cheap to add, never lost.
- **Bets predict.** A bet says what it expects to change. After shipping, the watcher compares. Wrong predictions are the most useful input to the next card.
- **Factory direction** uses the same loop with factory metrics (section 10).

## 8. Creativity

Agents converge on the average answer unless the process pushes them apart.

- **Diverge, then converge.** For anything visual or strategic, three agents get different briefs (safe, bold, unusual) and do not see each other's work. A separate critic compares. The developer picks from pictures, not text.
- **Fresh context.** Creative agents get the goal and the user, not the current solution, to avoid anchoring.
- **Simulated users.** Persona agents (beginner, powerlifter, returning after injury) walk through a prototype and report friction. Cheap, and a source of scenarios.
- **Outside scan.** Monthly, the [product scout](../../factory/scout.md) reads competitors, store reviews and forums. Scored proposals go to the idea bank, the best three to the developer ([0006](../decisions/0006-product-scout.md)).
- **Creativity budget.** About 10 to 15 percent of tokens reserved for experiments that may be thrown away. Without a reserved share, urgent work always wins.
- **Failed experiments are recorded** in `docs/experiments/` so they are not repeated.

## 9. Finding problems, now and later

| When | Mechanism | Finds |
|---|---|---|
| Before building | Spec critic, pre-mortem on architecture cards ("it is three months later and this failed; why?") | Ambiguity, missing cases, design risks |
| Before merge | CI, AI review, traceability | Code that breaks rules |
| Before release | Holdout scenarios, robot user on a real build, acceptance on the developer's phone | Things tests miss |
| After release | Crashlytics, usage anomalies, in-app feedback, store reviews | Real-world failures |
| Slowly | Drift audit, dependency and security scans, cost watch, stale-doc and stale-diagram checks | Decay |
| In the factory itself | Fire drills, sampled audit, metrics trends | A checker that stopped checking |

Every finding becomes an issue labelled `problem`. A triage agent sorts it into one of three kinds, because the fix differs:

- **Product bug**: code disagrees with the spec. Incident loop.
- **Spec gap**: the spec did not say. Spec lifecycle, usually the Clarify lane.
- **Factory gap**: the process let it through. Kaizen: add a deterministic check, not another sentence in a prompt.

## 10. Measuring the factory

Shown on the dashboard, reviewed weekly:

| Metric | Why |
|---|---|
| Developer minutes per shipped feature | The main goal: minimum human work |
| Lead time from idea to device | Speed of the whole line |
| Escaped defects (found after merge) | Reliability of verification |
| Reviewer disagreement rate in sampled audit; fire drills caught | Whether checkers still check |
| Cards per week, and share the developer approved unchanged | Candidates for promotion on the autonomy ladder |
| Cost per shipped feature | Economics |

## 11. Diagrams and visualisation

The developer wants to see and understand both the app and the factory. The risk with diagrams is that they go stale and then mislead. The approach:

### 11.1 Principles

1. **Diagrams are code.** Written as [Mermaid](https://mermaid.js.org/) text inside Markdown, in the repo, next to what they describe. GitHub renders them; changes show up in PR diffs; agents can read and edit them.
2. **Generate what can be generated.** A diagram derived from a file cannot drift from it: the pipeline diagram from `pipeline.yaml`, the data model from the schema, the screen map from the router.
3. **Link what cannot.** A hand-written diagram is a spec item like any other (section 4.5): it declares which paths it describes, and CI fails a PR that changes those paths without updating the diagram or stating `No spec impact: <reason>`.
4. **One screen each.** A diagram answers one question and fits one screen. More detail means another diagram, not a bigger one.
5. **Shown where the developer looks.** The **Карта** section on the dashboard renders every diagram in this file that has a `<!-- map: id -->` comment on the line before it (the Russian title for each id lives in the dashboard code); the weekly digest shows which changed.

### 11.2 The standard set

| Set | Diagram | Question it answers | Source |
|---|---|---|---|
| Factory (dim-forge `docs/design/`) | Parts map | What is the factory made of? | hand, linked |
| | Lines and sessions | Who does what? | hand, linked |
| | Loops | How does work move? | hand, linked |
| | Pipeline | Which stage are we in? | generated from `pipeline.yaml` |
| | Spec lifecycle | How does an idea become a rule? | hand, linked |
| | Autonomy ladder | Who decides what? | hand, linked; the table of types is generated from `autonomy.yaml` |
| Each app (product `docs/architecture/`) | System context | What does it talk to? | hand, linked |
| | Containers | What runs where? | hand, linked |
| | Data model | What is stored? | generated from schema |
| | Key flows | What happens when the user does X? | hand, linked, one per critical flow |
| | Screen map | How do screens connect? | generated from router |
| Each decision | Before / after pair | What does this decision change? | hand, frozen with the record |

### 11.3 How a diagram stays true

The same way every other spec item does: the four links of section 4.5. The picture of that mechanism, **Spec sync**, lives in [spec-sync.md](../../factory/spec-sync.md).

## 12. Edge cases considered

| Case | Handling |
|---|---|
| Token limit runs out mid-task | Small PRs and notes on disk mean any session can resume. A budget per loop; creative and audit work pause first, the feature loop last. |
| Both AIs agree on something wrong | Section 5: deterministic checks, holdouts, robot user, fire drills, sampled audit. |
| Two rules in the spec conflict | spec-lint catches ID problems; the critic looks for semantic conflict; builders stop and raise a spec issue instead of choosing. |
| Reviewer workflow is down | PRs queue. Nothing merges without review. An alert appears under "needs you" only after a set time. |
| An agent tries to weaken its own checks | Protected paths always escalate; review rules load from `main`; approvals are signed. |
| Spec grows too large to read | One feature per file, pruning rule, and the card shows only the change. The developer never reads the whole spec. |
| A second product starts | The kit is extracted into a template; the new repo starts with CI, reviewer, spec skeleton and diagram set already in place. |
| Too many cards | Daily cap; overflow is batched and ranked; chronic overflow is a kaizen issue (wrong autonomy levels). |
| Diagram tooling limits | Mermaid layout is automatic and sometimes ugly. One or two "poster" diagrams per repo may be hand-drawn SVG; everything else stays Mermaid. |

## 13. Rollout order

Each step is a small PR. Order is by how much risk or human time it removes.

1. ~~Accept or amend this model (decision 0005).~~ Done 2026-12-21.
2. `spec-lint` and traceability check in the product CI; spec critic role added to the spec stage.
3. ~~Daily digest; Map section on the dashboard rendering these diagrams.~~ Done: [digest.md](../../factory/digest.md), dashboard sections "Что изменилось" and "Карта".
4. ~~`factory/autonomy.yaml` with current levels~~ (done: [autonomy.md](../../factory/autonomy.md)); the "veto by default" card type was dropped on 2026-12-22 (see 6.2).
5. ~~`problem` and `idea` labels and triage; the incident loop documented.~~ Done: [problems.md](../../factory/problems.md), [ideas.md](../../factory/ideas.md).
6. Robot user on the Android build, daily.
7. Weekly loop: ~~kaizen review, direction card~~ (done: [weekly.md](../../factory/weekly.md)); ~~drift audit~~ (done: [audit.md](../../factory/audit.md)); sampled audit of merged PRs (not yet).
8. ~~Spec sync: generated blocks and spec-to-code links checked in CI, diagrams included.~~ Done for the factory: [spec-sync.md](../../factory/spec-sync.md). Product repos adopt the same contract.
9. ~~Fire drills~~ (done: [drills.md](../../factory/drills.md)); mutation testing (not yet).
10. GitHub App identity for agents; then branch protection.
11. Three labels for every message to the developer: ~~the convention, the dashboard view with check questions and the digest reminder for must-read items.~~ Done: [attention.md](../../factory/attention.md).

## 14. Alternatives considered

| Alternative | Why not (for now) |
|---|---|
| One session for factory and app | Mixed context, mixed priorities; factory work is always displaced by product urgency. |
| An orchestration framework (agent swarm platform) | Adds a system to maintain. GitHub (issues, PRs, Actions) already gives queue, trail and isolation. Revisit at 3+ products. |
| Fully dark: no human cards at all | Not a goal. The developer decides direction, features, look, money and architecture; the factory prepares those decisions and carries them out. |
| The factory starts and builds a product by itself | Not a goal (the developer, 2026-12-22). A new product is started by them, together with the factory. |
| Spec in a separate repo | Stronger isolation from builders, but spec and code change together; a protected folder plus CI guard gives the isolation at lower cost. |
| Gherkin for all scenarios | Readable but verbose; data tables for rules and Maestro flows for journeys are already in use and run directly. |
| Diagram tools with manual drawing (Figma, draw.io) | Prettier, but invisible in diffs and agents cannot keep them current. |
