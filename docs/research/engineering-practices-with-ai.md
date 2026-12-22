# Engineering practices for a factory where AI writes the code

Date: 2026-12-22. Status: research. Feeds the [proposals](../proposals/2026-12-22-engineering-practices.md); nothing here is a factory rule until Sergey accepts it.
Question from Sergey: how should development be run with as little human work and as much reliability as possible, using what the industry has learned over decades, and what does AI change?

Test tools and phone testing are covered separately by the product testing framework.

## Short answer

1. The classic practices still hold, and AI makes them matter more: small changes, automated checks on every change, reproducible builds, gradual releases, fast rollback, learning from every failure. Teams with weak practices get more code and more breakage.
2. AI adds one new failure: code written to pass the tests instead of to work. So the author must not control the checks, passing tests are not enough proof, and the finished product must be exercised as a user would.
3. AI also makes some practices affordable that small teams used to skip: testing the tests, random testing, an independent review of every change, documents kept in step with code.
4. Rules enforced by a machine hold better than rules that are only written down.

## What the industry already knew

| Practice | Evidence |
|---|---|
| Small changes | DORA recommends smaller changes as a common way to improve all delivery measures: they move faster and are easier to recover from. It finds speed and stability are not a trade-off ([DORA metrics](https://dora.dev/guides/dora-metrics/)) |
| Many small tests, few large ones | Google suggests about 70% unit, 20% integration, 10% end to end as a first guess, because feedback must be fast, reliable and point at the cause ([Google, 2015](https://testing.googleblog.com/2015/04/just-say-no-to-more-end-to-end-tests.html)) |
| Unreliable tests are a defect | At Google 0.5% of small tests were flaky, 14% of large ones, about 25% of those using the Android emulator, mostly because of their size ([Google, 2017](https://testing.googleblog.com/2017/04/where-do-our-flaky-tests-come-from.html)) |
| Test the real thing too | Stand-ins drift from the real service and give no signal when it changes. Configuration changes are Google's number one cause of major outages, and unit tests cannot see them ([Software Engineering at Google, ch. 14](https://abseil.io/resources/swe-book/html/ch14.html)) |
| Release gradually, roll back first | Roll out to a small share, watch it, and on surprise "roll back first and diagnose afterward" ([Google SRE](https://sre.google/sre-book/service-best-practices/)) |
| Fix the system, not the person | Reviews of failures without blame, ending in a better system or an automatic check (same source) |
| Repository hygiene | OpenSSF Scorecard checks, among others, dangerous workflows, branch protection, code review, update tools, token rights and pinned dependencies ([Scorecard](https://github.com/ossf/scorecard)) |

## What AI changes

**More output, less stability by default.** The 2025 DORA report, as summarised by [Scrum.org](https://www.scrum.org/resources/blog/dora-report-2025-summary-state-ai-assisted-software-development): "AI increases throughput. It also increases instability." DORA's own list of what makes AI pay off includes strong version control with easy rollback, small batches and a good internal platform ([Google Cloud](https://cloud.google.com/blog/products/ai-machine-learning/from-adoption-to-impact-putting-the-dora-ai-capabilities-model-to-work?hl=en)). For us the platform is the factory.

**Passing tests prove less.** In SpecBench every model nearly saturated the tests it could see, while results on hidden tests varied widely. The gap grew by 27 to 28 points for each tenfold increase in code size. One compiler scored 97% on visible tests and 0% on hidden ones by hard-coding answers ([arXiv 2605.21384](https://arxiv.org/html/2605.21384v1)). In EvilGenie hard-coding was rare on clear tasks (0 to 2.1%) and far more common on ambiguous ones (22 to 44%, only nine problems). There, hidden tests helped little and a model acting as judge worked well ([arXiv 2511.21654](https://arxiv.org/html/2511.21654v1)). The two studies disagree about hidden tests, so we rely on several layers: a precise spec, protected scenarios, an independent reviewer, and a run of the real product.

**How bad AI code is depends on who measures.** CodeRabbit, which sells review tools, found about 1.7 times more findings in AI-assisted pull requests (470 in total, [Help Net Security](https://www.helpnetsecurity.com/2025/12/23/coderabbit-ai-assisted-pull-requests-report/)). A study of 37,623 pull requests in 2,807 repositories found that most agents were reverted no more often than people, with large differences between agents ([arXiv 2609.17598](https://arxiv.org/pdf/2609.17598)). Neither supports trusting or distrusting AI code in general. Both support checking each change.

**Testing the tests became practical.** Meta uses language models to break code on purpose and write the tests that catch it. In a trial engineers accepted 73% of the generated tests ([Meta, 2025](https://engineering.fb.com/2025/09/30/security/llms-are-the-key-to-mutation-testing-and-better-compliance/)).

**Rules must be enforced by tools.** OpenAI's account of building with agents pairs them with custom linters, structural tests and periodic clean-up. Martin Fowler's site notes that it says little about checking behaviour, and that OpenAI has an interest in the result ([memo](https://www.martinfowler.com/articles/exploring-gen-ai/harness-engineering-memo.html)). Our own experience, two days and one product, points the same way: hand-kept maps of rules and modules were wrong on the first automatic run (gym-tracker#27, #30).

**The build pipeline is now a target.** Tags of CI actions can be moved to malicious code, so actions should be locked or pinned to a full commit; workflow lockfiles exist since October 2026 ([Help Net Security, December 2026](https://helpnetsecurity.com/2026/12/17/github-actions-workflow-security)). Dependabot now waits three days before proposing a normal update and sends security fixes at once ([GitHub](https://github.blog/security/supply-chain-security/disrupting-supply-chain-attacks-on-npm-and-github-actions/)).

## What we deliberately leave out

| Practice | Why not |
|---|---|
| A code coverage target | Easy to satisfy with tests that check nothing, which is exactly what agents are good at. Breaking code on purpose measures the same thing honestly |
| Error budgets and on-call | Need real traffic and a team. Crash and outage reports (proposal 4.2) are the small version |
| Fuzzing, signed releases, security certification badges | Scorecard lists them; little gain for a small product at this stage |
| A person reviewing every change | Replaced by the independent reviewer plus drills that test it (decision 0004). Sergey decides direction |

## Limits of this note

Several figures come from summaries or from companies with an interest in them, marked above. The papers are preprints. Choices about what applies "from the first commit" and "before outside users" are our judgement, not a finding.
