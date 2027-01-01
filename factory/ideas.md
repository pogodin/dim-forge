# Idea bank

Part of the [factory operating model](../docs/design/factory-operating-model.md), section 7. Decision: [0005](../docs/decisions/0005-factory-operating-model.md).

Ideas are cheap to add and never lost. Nobody has to act on one when it is filed.

## Adding an idea

Anyone (the developer, an agent, a watcher summarising user feedback) opens an issue labelled `idea` in the repo it concerns: the product repo for product ideas, dim-forge for factory ideas. Both are public. An idea that should stay closed (a new product, scores, judgements about competitors) goes to the private [dim-forge-notes](https://github.com/pogodin/dim-forge-notes), titled `[product] ...`; the [product scout](scout.md) files all of its ideas there.

```
Title: the idea in plain words
Body:
What: one line
Why: one line (who benefits, what gets better)
Source: the developer / agent / user feedback / outside scan (link if any)
```

The developer can simply say an idea in chat; the agent that hears it files the issue.

## What happens to ideas

- The strategist reads open `idea` issues when preparing the weekly direction card and scores them (impact, effort, risk, evidence).
- Only the developer accepts or declines an idea. How the issue is closed records their answer, so that it can be counted; an open idea has no answer yet.
- **Accepted: closed as completed**, when they take it, with a link to the spec change or roadmap entry that carries it on.
- **Declined: closed as not planned**, with one line saying why, so it is not proposed again without new evidence.
- Ideas never go straight to builders. The path is idea, bet, spec, build.
