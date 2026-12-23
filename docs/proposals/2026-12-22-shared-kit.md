# Proposal: one shared kit instead of copies

Status: **replaced** on 2026-12-22. Sergey chose to make dim-forge itself public instead, so products can use its workflows and rules directly and no third repository is needed. dim-forge has been public since 2026-12-23. The comparison below is kept as the record of what was duplicated.

The aim: a product inherits the factory's rules, skills and checks. Nobody writes the same change twice, and Sergey approves it once.

## What is duplicated today

Compared on 2026-12-22, `main` of both repositories.

| What | In dim-forge | In gym-tracker | State |
|---|---|---|---|
| AI reviewer script | `.github/ai-review/act.sh` | same path | **Out of step**: 270 lines against 195. gym-tracker waits for its copy of #104 |
| Reviewer helpers | `get-shots.sh`, `uses-only.py` | same path | Identical |
| Reviewer instructions | `reviewer-prompt.md` | same path | Mostly the same text; the description of the app and some triggers differ |
| Workflows `ai-review`, `ui-shots`, `secret-scan` | `.github/workflows/` | same path | Same logic; settings, comments and action versions differ, and `ai-review` also lacks #104 |
| Screenshot tool | `factory/ui-shots/ui-shots.mjs` | `scripts/ui-shots/ui-shots.mjs` | Identical, 217 lines |
| Spec sync | `factory/scripts/spec_sync.py` | `scripts/spec-sync.mjs` | The same rules written twice, in Python and in JavaScript |
| Rules for agents | `CLAUDE.md`, skill `working-with-code` | `CLAUDE.md` | Language, messages to Sergey and merging are written in both, in different words |
| Dependency updates | `.github/dependabot.yml` | same path | One folder path and a comment differ |

What it costs:

- About 20 merged gym-tracker pull requests repeat a dim-forge change. Most touch `.github/`, which always goes to Sergey, so he sees the same decision twice.
- A third product would make it three times.
- gym-tracker is public but links to private dim-forge 21 times, in 15 files. Those pages do not open for outside developers, nor for gym-tracker's own CI.

Some differences are legitimate and stay in the product: its spec, architecture, list of screens, protected paths, and what to deploy after a merge.

## What the platforms allow

- A public repository can call shared workflows only from **public** repositories ([GitHub](https://docs.github.com/en/actions/reference/workflows-and-actions/reusing-workflow-configurations)). So gym-tracker cannot call them from private dim-forge.
- Dependabot can keep references to shared workflows up to date ([GitHub](https://github.blog/changelog/2023-03-13-dependabot-updates-support-reusable-workflows-for-github-actions/)).
- A shared workflow can use actions from its own repository at the same commit, with `$/` ([GitHub](https://github.blog/changelog/2026-07-21-reference-same-repository-actions-with-self-repository-syntax/)).
- A plugin marketplace declared in a repository is not added in cloud sessions, where our agents work ([Claude Code](https://code.claude.com/docs/en/settings.md#settings-in-cloud-sessions)).
- In a project thread, `CLAUDE.md` and skills of every attached repository load. Seen in the thread that wrote this: it received both `CLAUDE.md` files and the dim-forge skill.

## Proposed solution

A small **public** repository, `factory-kit`, with only what products share. Products and dim-forge itself refer to an exact version of it.

```mermaid
flowchart TB
  DF["dim-forge (private)<br/>decisions, research, ideas,<br/>dashboard, accepted practices"]
  KIT["factory-kit (public)<br/>rules and skills for agents,<br/>reviewer, checks, screenshot tool"]
  GT["gym-tracker<br/>its spec, screens, settings"]
  NEXT["next product<br/>its spec, screens, settings"]
  KIT -->|"exact version"| DF
  KIT -->|"exact version"| GT
  KIT -->|"exact version"| NEXT
```

| Layer | In the kit | Left in the product |
|---|---|---|
| Checks and reviewer | The workflows and their scripts | A short file that calls them with this product's settings |
| Reviewer instructions | The common part | A page about this product |
| Spec sync | One implementation | Nothing |
| Rules and skills | `CLAUDE.md` with the common rules, `working-with-code` | Only product rules, plus a link to the kit |
| Rule documents | Review policy, messages to Sergey, spec sync, screenshots | Links that open for everyone |

The kit is attached to the Claude project as a third repository, so threads load its rules and skills. An agent that runs in CI checks out the kit first.

### How a change travels

1. A pull request in the kit. Everything there affects all products, so **Sergey approves it, once**.
2. The merge publishes a version.
3. Dependabot proposes the new version in each product. The exception he already accepted (dim-forge#88, #97) lets version-only updates merge without him, after the AI review and green checks.

### Safety

- The kit's `main` is locked on GitHub, which is free for a public repository. The exception is only as safe as that lock.
- References use the full commit hash.
- Protected paths common to all products are fixed in the kit. A product can add to them, not remove them.
- Dependabot checks the kit daily, without the waiting period used for other dependencies.

## Trade-offs

- A third repository to look after.
- A mistake in the kit can stop reviews in all products at once. Each product returns to the previous version by changing one line. If the reviewer itself is broken, Sergey merges that change by hand.
- A shared change reaches a product with a delay of up to about a day.
- The review policy and the rules for agents become public documents. The reviewer code and its instructions are already public in gym-tracker; decisions, research and ideas stay private.

## Alternatives

1. **Copies made by a bot.** dim-forge stays the source and a job opens pull requests with fresh copies.
   - Plus: no new repository.
   - Minus: each copy touches `.github/`, so a second exception to Sergey's approval is needed, and gym-tracker cannot check a copy against private dim-forge without a key.
2. **Copies with a check that they match.**
   - Plus: the cheapest, and a lag is visible at once.
   - Minus: shows the lag but removes neither the double work nor the double approval.
3. **Make dim-forge public and call it directly.**
   - Plus: no third repository.
   - Minus: opens ideas, plans and decisions to everyone, and cannot be taken back.
4. **A Claude plugin.**
   - Plus: made for sharing skills.
   - Minus: covers no CI checks, and one declared in the repository does not load in our cloud threads.
5. **A git submodule.**
   - Plus: one source.
   - Minus: a private one breaks gym-tracker's public CI, and workflows cannot run from a submodule folder.

## Steps

1. **Trial.** Create the kit and move only the secret scan: 29 lines, no keys. It proves the call, the version update and the merge without a second approval.
2. Rules, skills and rule documents. The 21 links are repointed.
3. Screenshots and spec sync.
4. The AI reviewer last, because it holds the merge key.

If the trial fails, the fallback is alternative 1, and nothing important has moved.

Open pull requests on the shared files (dim-forge#107, #109, gym-tracker#80, #85) land first in the old way.

## Not checked yet

- Whether Dependabot's pull requests pass keys to a shared reviewer. Step 4 depends on it; test it before moving the reviewer.
- How GitHub names the checks of a shared workflow. The lock on `main` and `act.sh` look checks up by name and may need new names.

An independent review by the Fable model reached the same choice, starting from the facts above and without being told this recommendation. Its strongest objection: with one product, a check that copies match (alternative 2) is cheaper and moves nothing sensitive. The kit pays off because changes to shared files come daily and more products are planned.
