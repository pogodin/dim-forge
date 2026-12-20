# Research: specs as the source of truth (state of the world, Dec 2026)

Status: research note testing Sergey's [thesis](../theses/spec-as-source-of-truth.md). Builds on the dark-factory notes ([landscape](dark-factory-landscape.md), [solopreneurs](dark-factory-solopreneurs.md)) and does not repeat them.
Last updated: 2026-12-19.

## Bottom line

- **The direction is mainstream; the strong version is not proven.** "Specifications are the new code" is a widely shared view (OpenAI's Sean Grove, 2025; GitHub, AWS, Thoughtworks all ship or rate spec-driven tools). But almost every tool in use today keeps code as the real source of truth and uses the spec to *steer* the agent.
- **"Spec-as-source" (humans edit only the spec, code is regenerated) has been tried and mostly retreated from.** The best-funded attempt (Tessl, $125M) dropped its spec-to-code framework in 2026. Smaller players (Codeplain) do it in narrow domains.
- **The strongest evidence is for the "spec doubles as tests" half of the thesis.** Executable scenarios, property-based tests and, for critical parts, machine-checked proofs give a verifiable link between spec and code. Prose specs alone show no measurable quality effect in the one large study.
- **The hard problem moves, it does not disappear:** from "is the code right?" to "is the spec right?". Nobody has a general answer yet.

## 1. Vocabulary: three levels of spec-driven development

Birgitta Böckeler (Thoughtworks) defined the levels most people now use ([martinfowler.com, Oct 2025](https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html)):

| Level | What it means | Where tools are |
|---|---|---|
| **Spec-first** | Write a spec before a task, use it to guide the agent, then it may go stale. | Almost all tools (Spec Kit, Kiro, plan modes). |
| **Spec-anchored** | Spec is kept and maintained alongside the code; tests enforce alignment. | BDD/Cucumber, Kiro property tests, OpenSpec aspires to it. |
| **Spec-as-source** | Humans edit only the spec; code is generated and never hand-edited. | Codeplain, former Tessl Framework. Rare. |

Sergey's thesis is **spec-as-source plus spec-as-tests**. Most of the industry is at spec-first.

## 2. What exists today

### 2.1 Spec-driven development (SDD) tools
- **GitHub Spec Kit** (open source, ~150k stars). Workflow: constitution → specify → plan → tasks. One spec per change branch, so in practice spec-first. ([Böckeler](https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html), [overview](https://dev.to/taskade/what-is-spec-driven-development-tools-and-evidence-2026-2127))
- **AWS Kiro** (IDE, GA Nov 2025). Requirements in Given/When/Then style → design → tasks. Notably turns acceptance criteria into **property-based tests** ("for any input…"), linked back to the requirement. Kiro itself says this is "evidence of correctness, not a proof". ([Kiro blog](https://kiro.dev/blog/property-based-testing/), [docs](https://kiro.dev/docs/specs/correctness/))
- **OpenSpec** (~75k stars, lighter, change-oriented; Thoughtworks Radar "Trial"). **BMAD** (role-based agent personas). ([overview](https://dev.to/taskade/what-is-spec-driven-development-tools-and-evidence-2026-2127))
- **Tessl**: launched as the spec-as-source bet ("GENERATED FROM SPEC – DO NOT EDIT"). The Framework stayed in closed beta, regeneration was non-deterministic, and by Dec 2026 Tessl repositioned as a skills registry and "software factory" platform. ([Böckeler](https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html); [CodeMySpec review](https://codemyspec.com/blog/tessl-review), a competitor, so read critically)
- **Codeplain** (Slovenia, $3M, 2025): the clearest live spec-as-source product. Specs in the open "Plain" language; on change, code is **regenerated from scratch**. Used by Incode to regenerate integrations when third-party APIs change. Token-saving claims are unverified. ([The New Stack, Jun 2026](https://thenewstack.io/codeplain-spec-driven-regenerative-code/))
- **Built-in plan modes** (Claude Code, Cursor, Codex execution plans) cover much of the same need with less ceremony. A visible counter-camp (e.g. Matt Pocock's skills) argues specs should be throwaway, not permanent artifacts.

### 2.2 Executable specifications (BDD and successors)
- BDD (Gherkin Given/When/Then, Cucumber) is the direct ancestor: the same text is a human-readable spec and an executable test. Critics call modern SDD "just BDD with branding" (Bryan Finster, quoted in [Piskala, arXiv 2602.00180](https://arxiv.org/html/2602.00180)).
- Thoughtworks Radar Vol. 35 (Nov 2026) puts **"tests as data over tests as code"** in Assess: test cases as YAML/JSON run by a harness, BDD cited as the earlier form. ([Radar techniques](https://www.thoughtworks.com/radar/techniques))
- StrongDM's dark factory uses **scenarios kept outside the codebase** as a holdout set (covered in [dark-factory-landscape.md](dark-factory-landscape.md)).

### 2.3 Formal methods with LLMs
- **Prediction:** Martin Kleppmann (Dec 2025): AI will make formal verification mainstream because the proof checker rejects bad proofs and forces retries; "the challenge will move to correctly defining the specification." ([blog](https://martin.kleppmann.com/2025/12/08/ai-formal-verification.html))
- **Large result:** Anthropic with Theorem (Oct 2026) report Claude proved 239 OSS-Fuzz entry points in 123 libraries crash-free for all inputs under 64 MB, checked in Rocq against compiled binaries, finding hundreds of bugs. The spec was built from existing test suites, and only covers "does not crash" plus harness assertions. (Reported via [AlphaSignal](https://alphasignal.ai/news/anthropic-s-claude-proves-239-open-source-libraries-crash-free-exposing-fuzzing-blind-spots) and [Karate Labs](https://karatelabs.io/formal-verification); primary post at anthropic.com/research/formal-verification, not fetched here.)
- **"Vericoding"**: generating code together with a machine-checked proof, now benchmarked in Dafny, Verus and Lean ([POPL 2026 / Dafny workshop](https://popl26.sigplan.org/details/dafny-2026-papers/13/A-benchmark-for-vericoding-formally-verified-program-synthesis)).
- **Specs themselves are often wrong.** Property-based testing on two LLM-era Lean benchmarks found ~10% of formal specs were underspecified (accepted wrong outputs). ([Proofs and Intuitions, May 2026](https://proofsandintuitions.net/2026/05/18/property-based-testing-specifications/)) AWS's Cedar team: proofs found 4 bugs, testing around the verified model found 21 more ([via Karate Labs](https://karatelabs.io/formal-verification)).
- Thoughtworks lists **TLA+ and Quint** (formal models) in Assess, recommended for steering agents on critical logic ([Radar](https://www.thoughtworks.com/radar/techniques)).

## 3. Evidence vs hype

| Claim | Evidence | Verdict |
|---|---|---|
| Specs make agents more reliable | 21 interviews + 470k spec files: practitioners report more reliable agents, but higher planning/review cost; used mostly for new features ([Agarwal et al. 2026](https://arxiv.org/abs/2608.25202)) | **Supported (qualitative)** |
| Spec artifacts reduce defects | 88,052 PRs in 119 repos: no detectable effect after matching; specs track task complexity ([Hill, ESEM 2026](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ESEM.2026.84)). Did not test Spec Kit/Kiro output. | **Not shown** |
| SDD tools beat no-spec agents | 50 Python tickets, one model: merge 80–84% vs 72%; defects 0.46 vs 0.86 per merged ticket; gain on features/pipelines, none on bug fixes/refactors; 7.9% of merged code didn't match its own spec ([Uvik benchmark](https://uvik.net/blog/spec-driven-development-benchmark/), vendor, small, noise ±10pp) | **Weak, positive, task-dependent** |
| Humans can edit only the spec and regenerate code | Tessl dropped it; regeneration non-deterministic ([Böckeler](https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html)); Codeplain works in narrow integration domain | **Unproven at product scale** |
| Spec can serve as tests | BDD (decades), Kiro property tests, StrongDM scenarios, formal proofs | **Supported, if the spec is executable** |
| AI can prove code matches a formal spec at scale | Anthropic/Theorem crash-freedom proofs; vericoding benchmarks | **Real, for narrow properties** |

## 4. Known failure modes

- **Markdown sprawl.** A date-display feature produced 8 files and ~1,300 lines of spec ([Marmelab](https://marmelab.com/blog/2025/11/12/spec-driven-development-waterfall-strikes-back.html)). Thoughtworks Radar Vol. 35 puts "AI-driven documentation sprawl" in **Caution**. Böckeler: "I'd rather review code than all these markdown files."
- **Agents ignore the spec**, duplicate existing code, or mark verification done without writing tests ([Marmelab](https://marmelab.com/blog/2025/11/12/spec-driven-development-waterfall-strikes-back.html), [Böckeler](https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html)).
- **Waterfall drift:** big upfront specs, double review (spec, then code).
- **Spec staleness:** the more implementation detail in a spec, the faster it rots ([Agarwal et al.](https://arxiv.org/abs/2608.25202)).
- **Historical warning:** model-driven development (UML/MDA, round-trip engineering) promised the same "edit the model, generate the code" and "never took off for business applications" (Böckeler). Spec-as-source risks MDD's rigidity *plus* LLM non-determinism.
- **Proof ≠ correct:** a proof only shows code matches the spec. A wrong spec is proven correctly (Kleppmann).

## 5. Where consensus is, end of 2026

1. Intent must be written down before delegating to agents; this is where most of the benefit comes from ("clarifying intent before delegating", Agarwal et al.). Thoughtworks' **"grilling"** (agent interviews you about the plan) is in Trial.
2. Use specs **selectively**: features, multi-file changes, API/schema changes. Skip them for small fixes.
3. Keep specs **short, intent-focused and pruned**; treat stale specs as a defect.
4. **Executable checks beat prose.** The part of the spec that matters most is the part a machine can run.
5. Formal methods are coming back for **critical cores**, driven by AI making proofs cheap; specifying the right property remains human work.
6. Pure spec-as-source is an open research bet, not a practice.

## 6. What this means for Sergey's thesis

What holds up:
- The shift of human work from code to intent and verification is well supported and matches the dark-factory consensus.
- "Spec doubles as regression tests" is the most solid part, and it is the part that makes the rest work.

What is uncertain:
- **Timing (2027).** Plausible for solo/agent-first shops like Factory; not for the industry at large, where most tools are still spec-first.
- **"Unambiguous and conflict-free" in natural-ish language** is the unsolved part. A spec precise enough to be unambiguous starts to look like code. The practical answer so far is layering: prose for intent, executable forms for precision.
- **Regenerate vs update.** Full regeneration from spec is non-deterministic today. Keeping code as a cached, derived artifact that agents update (and that the spec's tests guard) is the working pattern.

Suggested spec layer for Factory (to discuss):

| Layer | Form | Role | Who owns |
|---|---|---|---|
| 1. Intent | Short prose: problem, users, goals, non-goals | Why | Sergey |
| 2. Rules | Structured list of business rules, limits, edge cases, each with an ID | What, precisely | Sergey + agent (grilling) |
| 3. Scenarios | Gherkin or tests-as-data, each linked to rule IDs | Acceptance + regression tests; holdout from coding agents | Spec repo, agents cannot edit |
| 4. Properties | "For any…" invariants → property-based tests | Catch what examples miss | Agent drafts, human approves |
| 5. Formal (optional) | TLA+/Quint/Lean for payments, auth, concurrency | Proof for critical cores | Only where risk justifies it |

Code sits below layer 5 as a derived artifact. Agents may also run code → spec ("reverse") to detect drift: any behaviour in code without a rule ID is either a missing spec item or a bug. A good first test is to write the gym app ([requirements](https://github.com/pogodin/gym-tracker/blob/master/docs/product/product-requirements.md)) in this format and measure how often regenerated or modified code still passes layers 3–4.

## Sources

All links inline. Key: [Böckeler, 3 SDD tools](https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html) · [Hill, ESEM 2026](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ESEM.2026.84) · [Agarwal et al. 2026](https://arxiv.org/abs/2608.25202) · [Uvik benchmark](https://uvik.net/blog/spec-driven-development-benchmark/) · [Kiro property tests](https://kiro.dev/blog/property-based-testing/) · [Codeplain](https://thenewstack.io/codeplain-spec-driven-regenerative-code/) · [Tessl review](https://codemyspec.com/blog/tessl-review) · [Kleppmann](https://martin.kleppmann.com/2025/12/08/ai-formal-verification.html) · [Thoughtworks Radar](https://www.thoughtworks.com/radar/techniques) · [Sean Grove, "Specifications are the new code"](https://www.ai.engineer/talks/8rABwKRsec4-specifications-are-the-new-code) · [Marmelab](https://marmelab.com/blog/2025/11/12/spec-driven-development-waterfall-strikes-back.html) · [Piskala, arXiv 2602.00180](https://arxiv.org/html/2602.00180) · [PBT for formal specs](https://proofsandintuitions.net/2026/05/18/property-based-testing-specifications/).
