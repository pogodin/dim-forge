# Decision 0007: Factory memory

Status: **accepted for development** by Sergey on 2026-12-22, as group 5 of the [engineering practices proposals](../proposals/2026-12-22-engineering-practices.md). Groups 1 to 4 are being discussed one by one and are not part of this decision.
How it works: [factory memory](../../factory/memory.md).

## Problem

What we learn on gym-tracker stayed in gym-tracker or in chat. A next product would start without it, and Sergey would have to repeat himself.

## Decision

1. Agents record what may help other products as `lesson` issues.
2. Once a week Sergey gets up to five of them and decides which become part of the factory. He decides on every one; nothing enters by itself.
3. Accepted practices are kept in one list, and a script compares every product with it daily.

## Trade-offs

- A few minutes of Sergey's time a week.
- A good lesson can wait up to a week for a decision.
- The check reports and does not block.

## Alternatives

1. **Lessons become rules by themselves, Sergey can object.** Faster, but he rejected it on 2026-12-22: he decides what becomes part of the factory.
2. **A lesson line in every pull request.** Nothing is forgotten, but most lines would be filler.
3. **A document only.** No scripts to maintain, but nobody notices when a product stops following it.
