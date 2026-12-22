# Review and merge policy

Decision: [0004](../docs/decisions/0004-autonomous-merge.md). Implementation: [ai-review.yml](../.github/workflows/ai-review.yml), [act.sh](../.github/ai-review/act.sh), [reviewer instructions](../.github/ai-review/reviewer-prompt.md).

**Sergey never merges routine PRs.** Two independent AIs must agree: the agent that wrote the PR, and a separate reviewer session that runs in GitHub Actions. When they agree and CI is green, the PR merges by itself (squash). Sergey only takes decisions that change direction, and sees them as a short "before / after / why / trade-offs" in plain Russian, not as code.

## Flow

```
author agent ──opens PR──▶ ai-review (separate Claude session, different model)
                                │
         ┌──────────────────────┼──────────────────────────┐
     approve                 changes                    escalate
         │                      │                          │
 wait for CI green      comment with findings      wait for CI green, no conflict with main
 → squash-merge         → author fixes, pushes     (red or conflict → author fixes, no card)
                        → review runs again        → label needs-decision,
                        (after 3 rounds: escalate    "before / after" on PR + dashboard
                         as a dispute)             → Sergey approves (decision:approved)
                                                     → squash-merge
                                                   → or Sergey comments why not
```

## What goes to Sergey

Always, whatever the AI says (deterministic rule in the workflow):
- changes to `.github/` (CI, this reviewer), `spec/`, `factory/review-policy.md`, `factory/pipeline.yaml`, `factory/gates.md`;
- any PR with a `gate:*` label;
- any PR that changes a screen: the `ui-shots` check found a difference between the before and after pictures.

By the reviewer's judgement: architecture (new service, storage, queue, external or paid dependency, data flow), what Sergey or users see (UI, dashboard), cost, security and access, decision records, and disputes the two AIs could not settle in 3 rounds.

**An interface change is impossible until Sergey has looked at its before and after pictures and approved it.** Without the pictures there is no review, no card and no merge ([ui-shots.md](ui-shots.md)).

Everything else merges without him: bug fixes, refactors, tests, research and docs that decide nothing, status updates, implementation of already accepted decisions.

## One decision, one press

Between 2026-12-20 and 2026-12-22 Sergey pressed Approve 98 times on 64 PRs. 34 of those were repeats: 23 after red checks, 9 after a conflict with `main`, 2 for other reasons. So:

- **A card appears only when his approval can lead to a merge**: every other check is green and the branch does not conflict with `main`. Otherwise the PR gets `status:changes-requested` and goes to the author agent. A new push takes an old card off until the new commit is reviewed and green.
- **An approval stays valid when only `main` moved.** The workflow compares the approved commit with the new one: every line the PR itself adds or removes, in order, with its file and the heading or function above it. If all of that is the same, the workflow signs the new commit itself and merges after green checks. The AI review still runs on the new commit first. If any own line differs, the reviewer asks for changes, or Sergey sent the PR back after approving, he decides again.
- **After Approve, a red check or a conflict is the author agent's job.** Sergey is not asked to press again. If a check only needed another run, re-run it and then the failed `ai-review` job: the approval of that commit still counts. Short GitHub merge errors are retried automatically.

Tests: [test_ai_review.py](scripts/test_ai_review.py).

## Rules for author agents

1. Open the PR, subscribe to its activity, and do nothing else to get it merged. Never merge your own PR and never enable auto-merge.
2. On "changes": fix and push to the same branch. Disagree? Reply on the PR with the reason; the reviewer reads it on the next round.
3. Never add `decision:approved`. Only Sergey (or the dashboard on his behalf) adds it.
4. Keep PRs small and the description honest: the reviewer and Sergey's summary are built from it.
5. Answer Sergey's input from the dashboard decision card. Every card has a comment box and two buttons:

   | Button | What lands on the PR | What the author agent does |
   |---|---|---|
   | Approve (comment optional) | Signed approval comment; any text appears as **Sergey's note** | The PR merges as is. If there is a note, follow it up in a new PR (or tell him why not). |
   | Reject (comment required) | "↩️ Sent back by Sergey" + `status:sent-back`, `needs-decision` removed | Revise per his text and push, or answer on the PR if you think he missed something; the review escalates again if it still needs him. |

## Safety

- The workflow runs on `pull_request_target`, so the reviewer and merge rules always come from `main`. A PR cannot weaken its own review; changing the reviewer is itself escalated.
- The PR's code is checked out read-only into `pr-head/` and never executed by the reviewer job. CI runs it separately as before.
- Only PRs from branches of this repo opened by `pogodin` (the account agents use) or by `dependabot[bot]` are handled. Forks are ignored. Dependabot can't answer review findings or fix red checks: on "changes requested" an agent picks the PR up, or it is closed. Changes under `.github/` still go to Sergey.
- The `ai-review` status turns `success` just before the merge call and `error` if the merge fails, so branch protection may require `ai-review`.
- `.github/dependabot.yml` is exempt from the forced escalation (`ESCALATE_EXEMPT` in ai-review.yml): changes to the Dependabot configuration are the AI reviewer's call (Sergey, gym-tracker#84, 2026-12-22). Workflows, the reviewer's own files, permissions and secrets still escalate.
- Exception to the forced escalation for `.github/` (Sergey, dim-forge#88, 2026-12-22): a Dependabot PR whose commits are all Dependabot's and whose `.github/` changes are only action versions on `uses:` lines (`.github/ai-review/uses-only.py`) is decided by the AI review and green checks, like any other update. The reviewer may still escalate a risky update (new owner, breaking change). Other protected paths and `gate:*` labels still escalate.
- The repository variable `FACTORY_AGENTS=off` stops the review job (the off switch for all CI agents). While it is off nothing is reviewed, so nothing merges.
- `anthropics/claude-code-action` is pinned to a commit (it runs with our keys); bump it deliberately.
- The merge passes the reviewed commit SHA, so anything pushed after the review cannot slip in.
- A new push removes `decision:approved` and the card. An approval counts for the commit it was given for, or for one with the same own changes (see "One decision, one press"). Known limit: a line moved within the same section of a file is not noticed by that comparison; the AI review of the new commit is the safeguard.
- Agents and Sergey share one GitHub account, so GitHub can't tell who added a label. The dashboard button signs each approval (HMAC of `repo#pr@sha` with `DECISION_SIGNING_KEY`, a secret agents don't have) and the workflow verifies it. Once that secret is set, a bare label no longer approves. If Sergey approves while a re-review of the same commit is still running, the approval is kept: the review checks for a valid signature when it escalates and merges then (before 2026-12-21 such an approval was silently dropped).

## Setup (once per repo)

1. Secrets: see [ops/factory-secrets.md](../ops/factory-secrets.md).
2. Without `FACTORY_MERGE_TOKEN` merges use `GITHUB_TOKEN`, and push-triggered workflows are dispatched from `POST_MERGE_DISPATCH`.
3. Labels: `needs-decision`, `decision:approved`, `status:changes-requested` (`factory/scripts/sync-labels.sh`).
4. Keep `ai-review.yml` and `act.sh` identical in every factory repo; only `env` and `reviewer-prompt.md` differ.
