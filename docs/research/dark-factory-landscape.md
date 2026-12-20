# Research note: "Dark Factory" and agentic software development (Dec 2026)

Status: background research for the [project charter](../charter/project-charter.md). Short, not exhaustive. For the one-year timeline, solo-founder case studies and best practices, see [dark-factory-solopreneurs.md](dark-factory-solopreneurs.md).
Last updated: 2026-12-19.

## Where the term comes from

- **Manufacturing origin.** A "dark" or "lights-out" factory is a plant that runs without people on the floor, so nobody needs the lights on. The idea is decades old; in practice almost every real plant still keeps humans for maintenance, exceptions and changeovers.
- **Software usage (2026).** Dan Shapiro's "five levels" of AI coding (Jan 2026) runs from "spicy autocomplete" up to level 5, the "dark factory": specs go in, working software comes out, and no human writes or reads the code. ([Simon Willison's summary](https://simonwillison.net/2026/Jan/28/the-five-levels/))
- **The reference example.** StrongDM described its "Software Factory" (Feb 2026) with two rules: code must not be written by humans, and code must not be reviewed by humans. ([StrongDM](https://www.strongdm.com/blog/the-strongdm-software-factory-building-software-with-ai), [Simon Willison](https://simonwillison.net/2026/Feb/7/software-factory/))
  - Validation relies on **scenarios**: end-to-end user stories kept outside the codebase, like a holdout set the coding agents cannot see or game. Success is measured as a "satisfaction" rate, not just a green test suite.
  - They built a **"Digital Twin Universe"**: behavioral clones of external services (Okta, Jira, Slack, Google Workspace) so agents can test at high volume without touching real systems.
  - Their stated benchmark is about **$1,000 of tokens per engineer per day**, roughly $20k a month. Simon Willison flags this cost as the main reason to be cautious.

## What is real and what is hype

What looks real:
- Agents can now carry a well-specified task from spec to merged, tested code with little human typing. Teams report shipping real products this way.
- The bottleneck has moved from **writing code** to **specifying and verifying** it. Addy Osmani: "Verification, not generation, is the real constraint on a factory." ([Software Factories, Light and Dark](https://addyosmani.com/blog/software-factories/))

What is overstated (the "inflated" part):
- **Fully dark is rare and expensive.** Most credible practitioners now argue for a **"dim" factory**: humans at a few defined risk gates (architecture, auth, billing, public APIs, production release), automation everywhere else. ([MIT Technology Review, Dec 2026, sponsored by Sonar](https://technologyreview.com/2026/12/11/1152208/why-dim-software-factories-are-the-way-forward)) Note that piece is vendor-sponsored, but its conclusion matches independent voices like Osmani.
- **More code is not more product.** An NBER study cited there found lines of code up ~2,450% after agent adoption, but releases up only ~30%.
- **Comprehension debt.** Code grows faster than anyone understands it. Osmani reports a four-month fully automated run that ended in painful manual debugging.
- **Human review is a weak safety net when tired.** Wharton research cited by MIT TR: people followed AI advice 80% of the time even when it was wrong. AI judges also flip verdicts 7–17% of the time on identical reruns. So checks must be deterministic where possible and kept out of the agent's reach.
- **Productivity numbers are shaky.** METR's early-2025 study found experienced developers were ~19% *slower* with AI; its Feb 2026 update says newer data probably shows a speed-up but is too biased to say how much. ([METR update](https://metr.org/blog/2026-02-24-uplift-update/))

## Practical takeaways for Factory

1. Aim for a **dim factory**, not a dark one: decide per loop which steps can run unattended.
2. A loop can go fully automatic only if its check is **cheap, fast, hard to fake and immediate** (Osmani).
3. Keep **acceptance scenarios separate from the code** the agents edit (StrongDM's holdout idea).
4. Invest in **fakes / digital twins** of third-party services early, so agents can test freely.
5. Keep humans on: product direction, architecture, security, money flows, and the production release button.
6. Track token spend per product from day one; the dark-factory economics only work at certain margins.

## Further reading

- [Addy Osmani: Software Factories, Light and Dark](https://addyosmani.com/blog/software-factories/)
- [Tessl: Dark Factory pattern](https://tessl.io/patterns/agentic-development-workflow/dark-factory/)
- [Stanford Law: Built by Agents, Tested by Agents, Trusted by Whom?](https://law.stanford.edu/2026/02/08/built-by-agents-tested-by-agents-trusted-by-whom/)
- [Sonar: Dark factories](https://www.sonarsource.com/blog/dark-factories/)
- [Habr (RU): how to build fully autonomous software pipelines](https://habr.com/ru/articles/1034840/)
