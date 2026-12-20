# Decision 0004: PRs merge without Sergey, on consensus of two AIs

Status: **proposed** (asked for by Sergey, 2026-12-20). Becomes accepted when Sergey merges the PR that introduces it; that is the last PR he merges by hand.
Related: [review policy](../../factory/review-policy.md), [gates](../../factory/gates.md), [charter](../charter/project-charter.md)

## Context

On Day 0 Sergey had to merge every PR himself. The point of the factory is to find how little the owner needs to be involved. His position: all PRs merge by themselves; he only takes direction-changing decisions (architecture, UI, approach), presented as "this is how it was, this is what changes", ideally on the dashboard, not on GitHub.

## Decision

1. **Two-AI consensus replaces human merge.** The author agent opens a PR; a separate Claude session in GitHub Actions (different model, its own instructions, rules loaded from `main`) reviews it and returns approve / changes / escalate.
2. **approve + green CI = automatic squash merge.**
3. **changes** loop back to the author agent, up to 3 rounds, then escalate as a dispute.
4. **escalate** puts a plain-Russian decision card (title, before, after, why, trade-offs incl. risks, alternatives) on the PR and, next step, on the dashboard with an Approve button. Approve = label `decision:approved` → auto-merge.
5. A deterministic rule escalates changes to CI, the reviewer, `spec/` and factory rules, and gate PRs, whatever the AI says.
6. The four gates stay, but "approve = merge" becomes "approve = press Approve"; the merge is automatic.

## Consequences

- Sergey's GitHub work drops to zero for routine PRs.
- Every review run uses Claude quota (subscription token) or API credits. Estimate: a few cents to ~$0.30 per review with Sonnet; on Pro it shares the 5-hour limit.
- A reviewer mistake can merge a bad change. Mitigations: CI must be green, protected paths always escalate, squash merges are easy to revert, weekly Kaizen review samples merged PRs.
- One shared GitHub account means GitHub cannot tell agents from Sergey. A factory bot account (or GitHub App) later would allow real branch protection with required reviews.

## Next steps

- Dashboard: "Нужно ваше решение" section reading open `needs-decision` PRs, with Approve / Send back buttons (Cloudflare Pages Function behind Access, signed approvals).
- Bot identity for agents, then branch protection requiring the `ai-review` status.
