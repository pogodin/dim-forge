# Gates

A gate is a pull request with a `gate:*` label. Sergey's decision is made on that PR.

| Gate | Label | What the PR contains | What Sergey checks |
|---|---|---|---|
| Spec | `gate:spec` | Spec changes in `spec/`: features, rules, acceptance scenarios | Is this what I want built? |
| Architecture | `gate:architecture` | Architecture note, decision records, risks | Is the approach sound and affordable? |
| Acceptance | `gate:acceptance` | Build links, test report, what changed | Does it work on my phones? |
| Release | `gate:release` | Release notes, store listing, rollback plan | Ship it? |

## How to decide

- **Approve** = **merge** the PR on GitHub. The factory moves on.
- **Send back** = a comment saying why + the `status:sent-back` label. The responsible agent revises, removes the label and pings again.

Why merge and not GitHub's "Approve" review: agents open PRs under Sergey's own GitHub account, and GitHub does not let an author approve their own PR. If the factory later gets its own bot account, gates can switch to required reviews with branch protection.
- Every open gate shows on the [dashboard](../dashboard/) under "Где нужно ваше участие" (from `factory/status.json`), with a plain-language summary. One-tap approve there comes later.

## Every gate PR description has

1. **Summary**: what is decided, in 3–5 lines.
2. **Evidence**: checks, screenshots, test reports, links.
3. **Risks / open questions**.
4. **What happens after approval**.

## Other labels

`status:sent-back` (gate PR returned with a reason), `status:needs-sergey` (any PR waiting on Sergey outside a gate), `agent:builder`, `agent:architect`, `agent:spec`, `agent:release` (who made the PR), `kaizen` (factory improvement). Full list: [labels.yaml](labels.yaml).
