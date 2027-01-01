# Gates

A gate is a pull request with a `gate:*` label. The developer's decision is made on that PR.

| Gate | Label | What the PR contains | What the developer checks |
|---|---|---|---|
| Spec | `gate:spec` | Spec changes in `spec/`: features, rules, acceptance scenarios | Is this what I want built? |
| Architecture | `gate:architecture` | Architecture note, decision records, risks | Is the approach sound and affordable? |
| Acceptance | `gate:acceptance` | Video, link to the `dev` build, steps to try ([how](lifecycle.md#6-the-developer-sees-it-before-anyone-else)), test report | Is this what I wanted? |
| Release | `gate:release` | Release notes, store listing, rollback plan | Ship it? |

## How to decide

- **Approve** = the **Одобрить** button on the dashboard (section "Нужно ваше решение"). The PR then merges by itself once CI is green. The developer does not merge. See [review policy](review-policy.md).
- **Send back** = a comment saying why + the `status:sent-back` label. The responsible agent revises, removes the label and pings again.

Gate PRs always go through the AI reviewer first and reach the developer only when it finds no quality problems. Non-gate PRs merge on two-AI consensus; the reviewer escalates the ones that change direction.

Why a label and not GitHub's "Approve" review: agents open PRs under the developer's own GitHub account, and GitHub does not let an author approve their own PR. If the factory later gets its own bot account, gates can switch to required reviews with branch protection.
- Every escalated PR, gates included, shows on the [dashboard](../dashboard/) under "Нужно ваше решение" with its before / after card and the Одобрить / Вернуть buttons.

## Every gate PR description has

1. **Summary**: what is decided, in 3–5 lines.
2. **Evidence**: checks, screenshots, test reports, links.
3. **Risks / open questions**.
4. **What happens after approval**.

## Other labels

`status:sent-back` (gate PR returned with a reason), `status:needs-sergey` (an issue or PR waiting on the developer outside a gate; shown live on the dashboard, see [needs-you.md](needs-you.md)), `agent:builder`, `agent:architect`, `agent:spec`, `agent:release` (who made the PR), `kaizen` (factory improvement). Full list: [labels.yaml](labels.yaml).
