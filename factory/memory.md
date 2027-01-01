<!-- spec: covers=factory/memory/**,factory/scripts/test_memory.py,.github/workflows/memory.yml -->
# Factory memory

How the factory keeps what it learns, so the next product starts with it and the developer does not have to say it twice. Decision: [0007](../docs/decisions/0007-factory-memory.md).

**The rule above all others: nothing becomes a factory practice until the developer accepts it.** Research and lessons are proposals.

```mermaid
flowchart LR
  WORK["Work on a product:<br/>defect, setup trouble,<br/>research"] --> LES["Issue labelled<br/>lesson"]
  LES --> ASK["Fridays: request<br/>to the developer, up to 5"]
  ASK -->|"declined"| NO["Closed with<br/>their reason"]
  ASK -->|"accepted"| PRA["Practice in<br/>practices.yaml"]
  PRA --> CHK["Daily check of<br/>every product"]
  CHK -->|"missing"| ISS["One issue<br/>per product"]
```

## Lessons

When something learned on a product would help other products, open an issue labelled `lesson` in the repository where it was learned. Worth a lesson: a defect the checks missed, a setup step that took several tries, a tool that worked unusually well. Not worth one: anything about the features of that product. Search open and closed `lesson` issues first; a declined one is not proposed again without new facts.

```
Title: the general rule, one plain sentence without the product's name
Learned from: what happened, with a link
Applies to: which products (all, those with a server, ...)
Would become: a check, a practice, a template or a playbook, and what it costs
```

On Fridays `memory.yml` puts up to five waiting lessons in one request under "Где нужно ваше участие" on the dashboard. The agent that picks up their answer ([needs-you.md](needs-you.md)):

- **accepted**: adds the label `lesson:accepted`, opens the pull request that makes it real, and closes the lesson when that merges;
- **declined**: closes the lesson as not planned, with their reason.

## Accepted practices

[`memory/practices.yaml`](memory/practices.yaml) holds them, each with the date and place of their decision (a proposal, or their answer on a pull request); the tests refuse one without it. Every product has a file in [`memory/products/`](memory/products/). The factory itself is on the list too.

Every day the check compares each product with the practices that apply to it:

| Result | Meaning |
|---|---|
| ok | A script looked and it is there. Four practices work this way: limits on agents, the lock on `main` (asked from GitHub), pinned tools in CI, and the separation of `dev` and `prod` (names only, not keys) |
| declared | The product file names the place that implements it, and the text is still there. This does not prove that it works well |
| missing | Listed in one issue per product, labelled `problem` and `problem:factory-gap`, updated in place and closed when nothing is missing |

A new product starts with a file here. What the first check lists is its first work. For the lock on `main`, the developer imports [`protect-main-ruleset.json`](../ops/github/protect-main-ruleset.json) in the repository's settings; adjust the required checks to the product's CI first. The second ruleset, for the reviewer's own verdict, comes last: [setup](review-policy.md#setup-once-per-repo), point 7.

The practices are summed up for daily work in the skill [working-with-code](../.claude/skills/working-with-code/SKILL.md). Before outside users come, a product also passes [before-first-users.md](before-first-users.md).

## The off switch

Set the repository variable `FACTORY_AGENTS` to `off` (Settings, Secrets and variables, Actions, Variables) and no scheduled agent of dim-forge starts: audit, digest, drills. The scout and the weekly review run in the private dim-forge-notes, which has its own `FACTORY_AGENTS`: set it there too. A run that has already started finishes; cancel it on the Actions page. Any other value, or no variable, means on. gym-tracker's build agent has its own variable, `AI_BUILD_ENABLED`, and runs only when it is `true`.

## Limits

- Product repositories are cloned without a login, so a private product cannot be checked yet.
- The check reports. It does not block a merge, and nothing starts an agent when an issue appears: it waits for the next working session.
- Lessons are written by agents who notice them. The weekly drift audit and closed `problem` issues are good places to look, but no script finds lessons by itself.
