# Decision 0009: One standard for developing applications

Status: **proposed** (accepted when Sergey approves the pull request that adds it).
The standard: [factory/lifecycle.md](../../factory/lifecycle.md). Evidence: [research](../research/application-lifecycle.md).

## Problem

Sergey, 31 December 2026: separate development and production environments, a `dev` app beside the real one, a path for changing requirements and a meaning for version numbers are things nobody works without, and the factory did not have them as a standard. He wants one for every application, not only gym-tracker.

## Decision

The default product is a mobile app backed by our own server. One page describes the whole cycle and every product follows it. New in it: a product brief with the riskiest assumption; five kinds of incoming change; four severities; architecture records that say under which conditions they hold; nothing goes to a store before Sergey has seen a video and tried the `dev` build on his phone; `dev` and `prod` with nothing shared and a `dev` app with its own package; major, minor and patch with a weekly rhythm; conditions for adding `staging`.

```mermaid
flowchart LR
  subgraph B["Before"]
    direction TB
    B1["main"] --> B2["Test app<br/>same package name"]
    B1 --> B3["Store app<br/>same package name"]
    B2 --> B4["dev server<br/>Firebase 'testing'"]
    B3 --> B5["prod server<br/>Firebase 'prod'"]
    B6["One AI key"] --> B4
    B6 --> B5
  end
  subgraph A["After"]
    direction TB
    A1["main"] -->|"every merge"| A2["Gym Tracker Dev<br/>own package and icon"]
    A1 -->|"release: version, tag"| A3["Gym Tracker<br/>from the store"]
    A2 --> A4["dev server, Firebase 'dev'<br/>own AI key"]
    A3 --> A5["prod server, Firebase 'prod'<br/>own AI key"]
  end
  B ~~~ A
```

Three practices join the daily check of every product: P-19 (nothing shared between `dev` and `prod`), P-20 (the `dev` app installs beside the store app), P-21 (version, tag and notes for every release).

## Trade-offs

- Two of everything to set up for each product, and two of the 5 to 10 free Firebase projects.
- The app that is tested on every pull request has another package name than the one in the store. So a mistake that exists only in the store build is caught later, by the store's test track.
- Trying a build takes Sergey 10 to 20 minutes for each release with something new, and uploading to the store stays his work for now. At most one such release a week.
- Both servers stay in one Cloudflare account and share its free limits.

## Alternatives

| Option | For | Against |
|---|---|---|
| `staging` from the start | The usual picture in large companies | A third copy to pay for and keep alive, with nobody yet whom it protects |
| One Firebase project with two apps in it | Fewer projects | Test accounts, limits and crashes mix with real ones; Firebase advises against it |
| Release after every merge | Nothing waits | The store reviews each version, and people get updates daily |
| Date as the version (2027.1) | No discussion about the number | Does not say whether something important changed |
