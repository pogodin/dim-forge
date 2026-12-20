# Gates

A gate is a pull request with a `gate:*` label. Sergey's PR review is the decision.

| Gate | Label | What the PR contains | What Sergey checks |
|---|---|---|---|
| Spec | `gate:spec` | Spec changes in `spec/`: features, rules, acceptance scenarios | Is this what I want built? |
| Architecture | `gate:architecture` | Architecture note, decision records, risks | Is the approach sound and affordable? |
| Acceptance | `gate:acceptance` | Build links, test report, what changed | Does it work on my phones? |
| Release | `gate:release` | Release notes, store listing, rollback plan | Ship it? |

## How to decide

- **Approve**: GitHub review → Approve. The factory moves on.
- **Send back**: GitHub review → Request changes, with a comment saying why. The responsible agent revises and re-requests review.
- The **Gate Inbox** in the [dashboard](../dashboard/) lists every open gate PR across product repos, with its summary and evidence.

## Every gate PR description has

1. **Summary**: what is decided, in 3–5 lines.
2. **Evidence**: checks, screenshots, test reports, links.
3. **Risks / open questions**.
4. **What happens after approval**.

## Other labels

`status:needs-sergey` (any PR waiting on Sergey outside a gate), `agent:builder`, `agent:architect`, `agent:spec`, `agent:release` (who made the PR), `kaizen` (factory improvement). Full list: [labels.yaml](labels.yaml).
