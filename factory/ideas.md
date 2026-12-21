# Idea bank

Part of the [factory operating model](../docs/design/factory-operating-model.md), section 7. Decision: [0005](../docs/decisions/0005-factory-operating-model.md).

Ideas are cheap to add and never lost. Nobody has to act on one when it is filed.

## Adding an idea

Anyone (Sergey, an agent, a watcher summarising user feedback) opens an issue labelled `idea` in the repo it concerns: the product repo for product ideas, dim-forge for factory ideas.

```
Title: the idea in plain words
Body:
What: one line
Why: one line (who benefits, what gets better)
Source: Sergey / agent / user feedback / outside scan (link if any)
```

Sergey can simply say an idea in chat; the agent that hears it files the issue.

## What happens to ideas

- The strategist reads open `idea` issues when preparing the weekly direction card and scores them (impact, effort, risk, evidence).
- An idea that becomes a bet is linked from the roadmap and closed when the bet ships or is dropped.
- An idea that is rejected is closed with one line saying why, so it is not proposed again without new evidence.
- Ideas never go straight to builders. The path is idea, bet, spec, build.
