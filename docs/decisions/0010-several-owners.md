# Decision 0010: What happens when there are several owners

Status: **accepted** by Sergey on 1 January 2027 (the option "accept, build in parts").
The full proposal with its sources: [Several owners in one factory](https://claude.ai/artifact/WJnggQzYPcpkKevm95QruW).

## Problem

Sergey, 1 January 2027: somebody else may use this project, so no name belongs in the rules, and it has to be clear what happens when there are several people. Everything was built for one: one login, one list of cards, and an approval that did not say who pressed.

## Decision

- **One person decides each card.** The owner of a product decides about that product; the owner of the factory decides about its rules, money, access and which products exist. For a change that touches both, the owner of the factory decides after the owner of the product has commented.
- **One yes is enough, and the approval names the person.**
- **Anybody may object with a reason.** The card waits, an agent puts both options side by side, and the person it belongs to decides again. No vote and no veto. A dispute about whose area it is goes to the owner of the factory.
- **Requests to agents are open to everybody**; the result still goes to the person whose area it touches.
- **After two days without an answer** the card also goes to a deputy. A card is never approved by waiting.

Built in parts: first one word for the role (#186), then one place for the person and the name in the approval. Logins, addressees, objections and deputies come when there is a second person. How much of it works today: [factory/owners.md](../../factory/owners.md).

## What we give up

A product's owner can approve something the others dislike. The owner of the factory is a bottleneck for its rules. Until the last part is built, a second person cannot join.

## Alternatives

| Option | For | Against |
|---|---|---|
| Build everything now | Ready on the first day | Untested code on the merge path for a person who does not exist yet |
| Anybody approves anything | Almost nothing to build | Two people can take opposite decisions on the same day |
| Everybody must agree | No surprises | Every card waits for the slowest, and two people who disagree are stuck |
