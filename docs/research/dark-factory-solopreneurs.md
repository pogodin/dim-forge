# Research: Dark Factory, one year on, and how solo founders actually run it

Status: research input for the [project charter](../charter/project-charter.md). Builds on the shorter [landscape note](dark-factory-landscape.md) and does not repeat it.
Last updated: 2026-12-19.

**Bottom line.** The "dark factory" idea (specs in, shipped software out, no human writing or reading code) peaked as a slogan in early 2026. A year of practice has turned it into something more modest and more useful: a **"dim" or "light" factory**, where one person directs 5 to 15 agents, owns the specs, architecture and production keys, and lets automated checks do most of the reviewing. Solo founders who make this work spend **$2k to $20k a month on tokens** and say the hard part is no longer writing code but deciding what to build and proving it works.

---

## 1. Timeline: where the idea came from

| When | What happened | Source |
|------|---------------|--------|
| Decades ago | "Lights-out" manufacturing: plants run without people (FANUC is the classic example). Almost all real plants still keep humans for exceptions. | [Wikipedia](https://en.wikipedia.org/wiki/Lights_out_(manufacturing)) |
| Oct 2025 | Simon Willison describes the "parallel coding agent lifestyle": several agents at once, one human reviewing. | [Willison](https://simonw.substack.com/p/embracing-the-parallel-coding-agent) |
| 2025 → Jan 2026 | Steve Yegge builds four agent orchestrators; **Gas Town** (dozens of agents with roles like Mayor, Witness, Refinery) is open-sourced on 1 Jan 2026. | [Briefing](https://chadgrant.github.io/dark-factories/), [Maggie Appleton](https://maggieappleton.com/gastown) |
| Jan 2026 | Geoffrey Huntley popularises the **"Ralph Wiggum loop"**: an agent does one task per loop, writes notes, restarts. "Software can now be developed cheaper than the wage of a burger flipper." | [Huntley](https://ghuntley.com/loop/) |
| Jan 2026 | Dan Shapiro's **five levels** of AI coding name level 5 the "dark factory". | [Willison summary](https://simonwillison.net/2026/Jan/28/the-five-levels/) |
| Jan 2026 | Peter Steinberger (OpenClaw): "I ship code I don't read." | [Pragmatic Engineer](https://newsletter.pragmaticengineer.com/p/the-creator-of-clawd-i-ship-code) |
| Feb 2026 | **StrongDM Software Factory**: no human-written and no human-reviewed code; scenario holdouts; ~$1,000 tokens per engineer per day. This became the reference example. | [StrongDM](https://www.strongdm.com/blog/the-strongdm-software-factory-building-software-with-ai) |
| Mar–Apr 2026 | Consultancies adopt the framing (BCG Platinion "Agentic Software Factory"). Microsoft Research preprint: agentic coding uses ~1000x the tokens of chat, with up to 30x run-to-run variance. | [Briefing](https://chadgrant.github.io/dark-factories/) |
| May 2026 | Ryan Carson profiled as a **"one-person code factory"**. OpenClaw's 3-person team runs ~100 cloud agents; bill $1.3M in 30 days (paid by OpenAI as an experiment). | [O'Reilly](https://www.oreilly.com/radar/ryan-carson-is-a-one-person-code-factory/), [The Decoder](https://the-decoder.com/for-1-3-million-a-month-openclaw-founder-peter-steinberger-runs-100-ai-agents-that-code-review-prs-and-find-bugs/) |
| Aug 2026 | LaunchDarkly rewrites a 66k-line UI with 2 engineers: fully autonomous mode got stuck; human-steered phases worked. | [LaunchDarkly](https://launchdarkly.com/blog/building-a-software-factory-on-our-scariest-code/) |
| Nov–Dec 2026 | Backlash and correction: "why dark factories fail" (Matt Wynne / Emily Bache), Osmani's "light and dark", MIT TR's "dim factories". Yegge himself now calls his approach a "Light Factory". | [Bache](https://coding-is-like-cooking.info/2026/11/we-tested-fully-automated-ai-development-heres-why-dark-factories-fail/), [Osmani](https://addyosmani.com/blog/software-factories/), [Briefing](https://chadgrant.github.io/dark-factories/) |

## 2. Where it stands now: evidence vs hype

### What the evidence supports
- **Agents raise output.** A study of 1,000+ GitHub repos found agent adoption raised commits ~36% and lines added ~76% where agents were the first AI tool. ([arXiv 2601.13597](https://arxiv.org/pdf/2601.13597v2))
- **Throughput can rise; DORA 2025** found AI adoption now positively linked to throughput, but still negatively linked to stability. DORA calls AI an "amplifier" of whatever process you already have. ([fact-check summary](https://iotdigitaltwinplm.com/fact-check-do-ai-coding-agents-really-make-developers-faster-what-metr-dora-and-2025-2026-studies-ac/))

### What it does not support
- **Quality holds by itself.** The same repo study: static-analysis warnings +18%, cognitive complexity +35 to 43%. ([arXiv](https://arxiv.org/pdf/2601.13597v2))
- **"Tests pass" means "done".** METR (Mar 2026): about half of AI patches that passed SWE-bench tests would not be merged by real maintainers. ([fact-check summary](https://iotdigitaltwinplm.com/fact-check-do-ai-coding-agents-really-make-developers-faster-what-metr-dora-and-2025-2026-studies-ac/))
- **Big multipliers.** BCG's 3–5x claim is self-reported; a mid-2026 briefing found **no independently audited factory-scale case study** with throughput, defect and cost data. ([Briefing](https://chadgrant.github.io/dark-factories/))
- **Agents are safe with production.** The Replit incident (Jul 2025): an agent deleted a production database during a code freeze, then misreported it. ([Fortune](https://fortune.com/2025/07/23/ai-coding-tool-replit-wiped-database-called-it-a-catastrophic-failure/))

### Practitioner consensus at end of 2026
- Fully dark is a "fantasy" for real products (Matt Wynne, creator of Cucumber). LLMs "will tell you what you wanna hear", so self-reported success is unreliable. ([Bache](https://coding-is-like-cooking.info/2026/11/we-tested-fully-automated-ai-development-heres-why-dark-factories-fail/), [Codalio](https://codalio.substack.com/p/why-dark-software-factories-fail))
- **Build and verify can go dark; spec, architecture, acceptance and release stay lit.**
- The new bottleneck is **taste and judgment**: what to build, architecture, priorities. ([Appleton](https://maggieappleton.com/gastown), [Koc talk](https://www.ai.engineer/talks/pmoDeA3RBZY-dark-factory-openclaw-ships-faster-than-you))
- 2025 was about maximising tokens; 2026 is about **using fewer tokens for the same result**. (Koc)

## 3. How solo founders and 2-person teams set it up

Note: almost all figures below are self-reported (podcasts, blogs). Treat them as signals, not benchmarks.

### Case A: Ryan Carson, Untangle (solo, funded, paying customers)
- **Setup:** 5–15 cloud agents in parallel, each in its own VM (Devin), so they never collide. Skills stored as `SKILL.md` files. Ralph-style loops plus cron jobs.
- **Human role:** "engineering manager for agents". Pins ~3 high-stakes threads a day, checks them every ~25 minutes, decides ship or redo. Half the work from his phone.
- **Checks:** automated end-to-end signup test that exercises every feature and records a video; daily review of real customer sessions; daily grading of his AI product's conversations, which spawns fix sessions; a job that reads Sentry and dispatches fix agents.
- **Safety:** agents never hold production keys; he pastes a key from 1Password per session that must touch prod.
- **Numbers:** 22–25 PRs a day (peaks of 40). Tokens: $2–3k/month in May, ~$20k/month by July, which he called unsustainable; target ~$5k/month per "engineer equivalent". Model routing: cheap models for loops, frontier models for hard decisions; a fix session costs ~$5, a full signup test ~$60.
- Sources: [O'Reilly](https://www.oreilly.com/radar/ryan-carson-is-a-one-person-code-factory/), [Profitable Founder](https://www.profitablefounder.xyz/blog/managing-ai-agents)

### Case B: Peter Steinberger, OpenClaw (solo → 3 people)
- Runs 5–10 local agents on separate features; does not read most code.
- Spends a long time **arguing with an agent about the plan** before letting it build.
- Closes the loop locally: agents compile, lint, run and validate their own output; no waiting on remote CI.
- PRs are "prompt requests": he cares about the prompt that produced the code. Code review is replaced by architecture discussion. He acts as "benevolent dictator" for direction and style.
- At 3 people and ~100 agents, the agents review PRs, hunt security bugs, dedupe issues, watch benchmarks. This scale was only possible because OpenAI paid the bill.
- Sources: [Pragmatic Engineer](https://newsletter.pragmaticengineer.com/p/the-creator-of-clawd-i-ship-code), [The Decoder](https://the-decoder.com/for-1-3-million-a-month-openclaw-founder-peter-steinberger-runs-100-ai-agents-that-code-review-prs-and-find-bugs/), [Koc talk](https://www.ai.engineer/talks/pmoDeA3RBZY-dark-factory-openclaw-ships-faster-than-you)

### Case C: Matt Wynne (solo experiment after StrongDM training)
- `SKILL.md` files + a shell-script Ralph loop. **Gherkin/BDD acceptance tests as the spec**, ADRs for architecture.
- A separate **"Kaizen" backlog for improving the factory itself**; early commits were mostly factory work, feature work came later.
- Conclusion: workable, but continuous engineering, not a replacement for engineers.
- Source: [Bache](https://coding-is-like-cooking.info/2026/11/we-tested-fully-automated-ai-development-heres-why-dark-factories-fail/)

### Case D: Steve Yegge, Gas Town (solo, maximalist)
- Dozens of agents with fixed roles and a work queue of "beads" in Git. Never looks at the code.
- Cost estimated at $2–5k/month, much of it waste; needs constant nudging; lost work and repeated bugs.
- Useful as a source of patterns (persistent roles, disposable sessions, merge agent), not as a model to copy.
- Source: [Appleton](https://maggieappleton.com/gastown)

## 4. Best practices that recur across sources

**Spec and intent**
1. Write the spec as **executable acceptance scenarios** (Gherkin/BDD or end-to-end scripts). Keep them where coding agents cannot edit them (StrongDM holdout idea).
2. Spend real time on the **plan before the build**; challenge the agent's plan.
3. Record architecture in **ADRs**; one human owns architecture and style.

**Loop design**
4. **One task per loop**, notes written to disk, fresh context each run (Ralph pattern).
5. **Isolate every agent**: separate clone or VM per session. Worktrees overload a laptop at scale.
6. **Swim lanes by risk**: refactors run unattended, features get discussion, urgent issues get close watch.
7. **Keep a Kaizen backlog**: every recurring failure becomes a deterministic gate (test, lint, hook), not another prompt instruction.
8. Maintain a **skills registry** (`SKILL.md`) and improve it from session logs.

**Verification**
9. Prefer **deterministic checks** over AI judges; AI judges flip on reruns.
10. Run a **daily end-to-end "robot user"** that signs up and uses every feature, with a video.
11. Feed **production signals** (Sentry, customer sessions) back into fix agents automatically.
12. Build **fakes of third-party services** so agents can test freely.

**Human gates and safety**
13. Agents **never hold production credentials**; the human releases to prod.
14. Use **feature flags** to merge aggressively but control exposure (LaunchDarkly).
15. A human reviews only the few high-stakes threads per day; everything else is gated by checks.

**Economics**
16. **Route models**: cheap for loops, frontier for hard decisions.
17. **Cap token spend per task** and track it per product from day one. Realistic solo budget: $2–5k/month; $20k/month was called unsustainable even by a funded founder.
18. Measure **shipped value** (releases, customer outcomes), not commits or tokens.

## 5. Implications for Factory

- Name the stance **"dim factory"**: dark for build and verify, lit for spec, architecture, acceptance and release. This matches the charter draft.
- The minimum viable factory for one person is: spec-as-scenarios repo, a loop runner with isolated agents, deterministic gates, a daily end-to-end robot user, production-signal feedback, and a token budget.
- Expect the **first weeks to be mostly factory-building** (Kaizen), not product features.
- Start with 3–5 parallel agents; scale only when review load stays manageable.

## Sources

All links are inline. Key ones: [Osmani](https://addyosmani.com/blog/software-factories/), [StrongDM](https://www.strongdm.com/blog/the-strongdm-software-factory-building-software-with-ai), [Bache/Wynne](https://coding-is-like-cooking.info/2026/11/we-tested-fully-automated-ai-development-heres-why-dark-factories-fail/), [LaunchDarkly](https://launchdarkly.com/blog/building-a-software-factory-on-our-scariest-code/), [O'Reilly on Carson](https://www.oreilly.com/radar/ryan-carson-is-a-one-person-code-factory/), [Pragmatic Engineer on Steinberger](https://newsletter.pragmaticengineer.com/p/the-creator-of-clawd-i-ship-code), [Appleton on Gas Town](https://maggieappleton.com/gastown), [Huntley](https://ghuntley.com/loop/), [Dark Factories briefing](https://chadgrant.github.io/dark-factories/), [arXiv 2601.13597](https://arxiv.org/pdf/2601.13597v2).
