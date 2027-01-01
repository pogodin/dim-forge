# Review and merge policy

Decision: [0004](../docs/decisions/0004-autonomous-merge.md). Implementation: [ai-review.yml](../.github/workflows/ai-review.yml), [act.sh](../.github/ai-review/act.sh), [reviewer instructions](../.github/ai-review/reviewer-prompt.md).

**The developer never merges routine PRs.** Two independent AIs must agree: the agent that wrote the PR, and a separate reviewer session that runs in GitHub Actions. When they agree and CI is green, the PR merges by itself (squash). The developer only takes decisions that change direction, and sees them as a short "before / after / why / trade-offs" in plain Russian, not as code.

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
                         as a dispute)             → the developer approves (decision:approved)
                                                     → squash-merge
                                                   → or the developer comments why not
```

## What goes to the developer

By what the change **does**, whatever its description says. The rules are one table for all products, [decision/policy.yaml](decision/policy.yaml), applied from `main`; how they work, change and are tested is in [decision.md](decision.md). In short:

| The rules say | What happens |
|---|---|
| A point of the **constitution** matches: a changed screen, a `gate:*` label, the files of the merge path and the agents' rules, a new secret, wider permissions, somebody else's action, what the product promises, stored data, a decision record, a removed check, looser rules, or something unreadable | Always the developer. No rule can lower it |
| `owner`, for example a new trigger, a changed command in a job with a secret, a step lost from a check | the developer |
| `ai-clear`, for example changed test settings, a deleted test, a new library | The reviewer must answer a named question. Anything but a clear "yes" goes to the developer |
| `report` | Merges after the review and green checks, with a line in the digest |
| `silent` | Merges after the review and green checks |

The AI can add a reason to ask the developer and answer a named question; it can never remove a card that the rules demand, so PR text cannot argue its way past them. Each run lists what it found in the job summary ("What the change does"). If the rules cannot be applied, everything goes to the developer; if they give no answer at all, nothing merges.

By the reviewer's judgement: architecture (new service, storage, queue, external or paid dependency, data flow), what the developer or users see (UI, dashboard), cost, security and access, decision records, and disputes the two AIs could not settle in 3 rounds.

**An interface change is impossible until the developer has looked at its before and after pictures and approved it.** Without the pictures there is no review, no card and no merge ([ui-shots.md](ui-shots.md)).

Everything else merges without them: bug fixes, refactors, tests, research and docs that decide nothing, status updates, implementation of already accepted decisions.

## One decision, one press

Between 2026-12-20 and 2026-12-22 the developer pressed Approve 98 times on 64 PRs. 34 of those were repeats: 23 after red checks, 9 after a conflict with `main`, 2 for other reasons. So:

- **A card appears only when their approval can lead to a merge**: every other check is green and the branch does not conflict with `main`. Otherwise the PR gets `status:changes-requested` and goes to the author agent. A new push takes an old card off until the new commit is reviewed and green.
- **A card has every field of their template** ([attention.md](attention.md)): problem, solution, benefits, trade-offs, alternatives, recommendation. A script checks it (`card.sh`). If some are missing, the AI is asked once more, only for them; if they are still missing, there is no card. Before 2027-01-01 a rule could send them a change that the reviewer would have approved, with one sentence of summary (gym-tracker#157).
- **An approval stays valid when only `main` moved.** The workflow compares the approved commit with the new one: every line the PR itself adds or removes, in order, with its file and the heading or function above it. It also compares the before and after pictures of the screens, which the `ui-shots` check retakes against the current `main` on every push: if another PR changed the interface meanwhile, they differ. If the lines and the pictures are all the same, the workflow signs the new commit itself and merges after green checks. The AI review still runs on the new commit first. If any own line or picture differs, the reviewer asks for changes, or the developer sent the PR back after approving, they decide again.
- **After Approve, a red check or a conflict is the author agent's job.** The developer is not asked to press again. If a check only needed another run, re-run it and then the failed `ai-review` job: the approval of that commit still counts. Short GitHub merge errors are retried automatically.

Tests: [test_ai_review.py](scripts/test_ai_review.py), [test_card.py](scripts/test_card.py).

## Rules for author agents

1. Open the PR, subscribe to its activity, and do nothing else to get it merged. Never merge your own PR and never enable auto-merge.
2. On "changes": fix and push to the same branch. Disagree? Reply on the PR with the reason; the reviewer reads it on the next round.
3. Never add `decision:approved`. Only the developer (or the dashboard on their behalf) adds it.
4. Keep PRs small and the description honest: the reviewer and the developer's summary are built from it. If the change can go to the developer, write the problem, the solution, the benefits, the trade-offs and the alternatives into the description.
5. Answer the developer's input from the dashboard decision card. Every card has a comment box and two buttons:

   | Button | What lands on the PR | What the author agent does |
   |---|---|---|
   | Approve (comment optional) | Signed approval comment; any text appears as **the developer's note** | The PR merges as is. If there is a note, follow it up in a new PR (or tell them why not). |
   | "Not mine" ticked with Approve | A comment with a line that the developer signed | Add the line to `factory/decision/cases.yaml` and, if the comment allows it, loosen that rule. It needs no card ([decision.md](decision.md#how-a-rule-changes)). |
   | Reject (comment required) | "↩️ Sent back by Sergey" + `status:sent-back`, `needs-decision` removed | Revise per their text and push, or answer on the PR if you think they missed something; the review escalates again if it still needs them. |

## Safety

- The workflow runs on `pull_request_target`, so the reviewer and merge rules always come from `main`: the product's `main` for the call and its own files, dim-forge's `main` for everything else. A PR cannot weaken its own review; changing the reviewer is itself escalated.
- The PR's code is checked out read-only into `pr-head/` and never executed by the reviewer job. CI runs it separately as before.
- Only PRs from branches of this repo opened by `pogodin` (the account agents use) or by `dependabot[bot]` are handled. Forks are ignored. Dependabot can't answer review findings or fix red checks: on "changes requested" an agent picks the PR up, or it is closed. Changes that give a workflow more power still go to the developer.
- The `ai-review` status turns `success` just before the merge call and `error` if the merge fails, so branch protection may require `ai-review`.
- Dependabot updates of action versions (the developer, dim-forge#88, 2026-12-22) need no exception any more: a version change of an action the workflow already uses is not a gain, unless the action loses its commit pin.
- The repository variable `FACTORY_AGENTS=off` stops the review job (the off switch for all CI agents). While it is off nothing is reviewed, so nothing merges.
- `anthropics/claude-code-action` is pinned to a commit (it runs with our keys); bump it deliberately.
- The merge passes the reviewed commit SHA, so anything pushed after the review cannot slip in.
- Comments are read by author: decision cards and review rounds only from the workflow (`github-actions[bot]`), a send-back only from the owner's account (the dashboard posts as it), and an approval only with a valid signature. Text from any other account on a PR is never treated as a card, a round, a send-back or an approval.
- A new push removes `decision:approved` and the card. An approval counts for the commit it was given for, or for one with the same own changes and pictures (see "One decision, one press"). Known limit: a line moved within the same section of a file is not noticed by that comparison; the AI review of the new commit is the safeguard.
- Agents and the developer share one GitHub account, so GitHub can't tell who added a label. The dashboard button signs each approval (HMAC of `repo#pr@sha` with `DECISION_SIGNING_KEY`, a secret agents don't have) and the workflow verifies it. A bare label approves nothing, and without that secret the reviewer merges nothing.
- **An approval is for the commit whose card they saw.** Each card names its commit (`<!-- ai-review:card sha=... -->`, first line of the comment). The dashboard shows and signs a card only while that commit is the head of the pull request, and the workflow counts their approval only for the commit of the newest card before it in the comments. Before 2026-12-28 the dashboard signed whatever the head was: on gym-tracker#144 they pressed Approve 15 seconds after a push, under the card of the commit before it, and the new commit merged with no card of its own. Markers count only at the start of a comment, because further down is text the reviewer wrote. A card from before that date names no commit and keeps the old rule until the pull request gets a new card.
- **One run at a time for each pull request, and the run that finds their approval applies it.** A review and the run their press starts share one queue (`concurrency` in the workflow): the press waits for a running review to end and then acts on what it left; a new push cancels both. A review that reaches "escalate" and finds a valid approval of the commit merges in the same run, from what it already knows; it reads nothing back from GitHub. A run their press starts never ends green without a merge: if the pull request is already merged it stops, and if the review of the commit never finished it says so in red, the pull request goes to the author agent to run the review again, and the approval stays. Before 2026-12-28 each of the two could leave the merge to the other, and on gym-tracker#144 both did.

### The reviewer's own identity

The reviewer posts its result twice: as the status `ai-review`, with the job's own token, and as `factory-verdict`, with its own GitHub App. The app can do one thing, write commit statuses. Its private key, `FACTORY_REVIEWER_KEY`, is in the environment `factory`, so GitHub hands it only to runs from `main`. The lock on `main` names the app as the only accepted source of `factory-verdict` ([ruleset](../ops/github/factory-verdict-ruleset.json)).

- The app speaks only about reviews against `main`, and never says "success" for a pull request whose base branch was changed: open a new one instead.
- The lock needs no `factory-verdict` until the ruleset is added, and nothing is posted while the key is missing. So set up in this order: app, key, one pull request that shows the status, ruleset.
- If the app stops working, nothing merges. The log of the `ai-review` job says why; the developer can switch this one ruleset off, the other lock stays.

## Setup (once per repo)

1. Secrets: see [ops/factory-secrets.md](../ops/factory-secrets.md).
2. `FACTORY_MERGE_TOKEN` and `DECISION_SIGNING_KEY` are both required. Without one of them the reviewer stops, writes "Set-up: ... is missing" to the pull request's status and merges nothing. It never falls back to the job's own token: merges made with that token start no workflows on `main`, so nothing would be deployed or built.
3. Labels: `needs-decision`, `decision:approved`, `status:changes-requested` (`factory/scripts/sync-labels.sh`).
4. The reviewer lives only here. A product has its own `.github/workflows/ai-review.yml` with the same `pull_request_target` trigger, one job **named `ai-review`** (`act.sh` finds its own checks by that name) with the permissions listed in [ai-review.yml](../.github/workflows/ai-review.yml), and one line: `uses: pogodin/dim-forge/.github/workflows/ai-review.yml@main`. Under `secrets:` it names `CLAUDE_CODE_OAUTH_TOKEN`, `FACTORY_MERGE_TOKEN`, `DECISION_SIGNING_KEY` and `FACTORY_REVIEWER_KEY`. The values of the last three are in its environment `factory`, and [GitHub leaves them empty when the caller does not name them](https://github.com/actions/runner/issues/4453). Example: [gym-tracker](https://github.com/pogodin/gym-tracker/blob/main/.github/workflows/ai-review.yml).
5. The product's protected files: add its `areas` to `factory/decision/policy.yaml` here. Until then every pull request there goes to the developer. In the product itself one file is required, `.github/ai-review/reviewer-notes.md`, read from its `main`: what the reviewer must know about this product; it is added after the common [instructions](../.github/ai-review/reviewer-prompt.md). Without it the review fails and nothing merges.
6. Another file there, `expected-checks.txt`, lists the workflows that must start on every pull request into `main`. A check that never started is not red, so without the list nobody notices it. If one has not started within 10 minutes, the reviewer does not merge and names it. List only workflows without a `paths` filter. Without the file this is not checked.

7. The reviewer's app: install it on the repository, add `FACTORY_REVIEWER_KEY` to the environment `factory` and the app's number as the repository variable `FACTORY_REVIEWER_APP_ID`. When a pull request shows `factory-verdict`, put that number into [the ruleset](../ops/github/factory-verdict-ruleset.json) and import it (Settings, Rules, Rulesets, New ruleset, Import).

## One reviewer, every product

A change merged here works in every product from its next review on, so one approval is enough. The other side: a mistake here stops merging everywhere. So each change of the reviewer is followed by [one harmless pull request](drills.md#after-a-change-to-the-reviewer) in a product, which must merge by itself. The fix is then made here, and if the reviewer cannot merge its own fix, the developer switches the lock on `main` off for one merge (repository Settings, Rules).
