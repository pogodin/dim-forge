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

Always, whatever the AI says, by what the change **does** (`.github/ai-review/escalate.py`, run from `main`; Sergey chose this over path lists on 2026-12-22):

| # | Condition | Result |
|---|---|---|
| 1 | Screens look different (`ui-shots`), or a `gate:*` label | Sergey |
| 2 | The trust core changes: files listed in `.github/ai-review/trust-core.txt` (this reviewer, its workflow, review policy, gates, pipeline, `autonomy.yaml`, agent rules, the dashboard's signing code, the screenshot tool). A trust-core workflow whose only change is action versions does not count. | Sergey |
| 3 | A workflow gains power: a new secret reference, wider `permissions`, changed triggers (new times for an existing schedule are not a gain when it runs no more often and every `github.event.schedule` condition matches the new times), a new third-party action, an action that loses its commit pin, a new workflow holding secrets or write access, or a `.github/` script that such a job runs. Anything the script cannot read counts as a gain. | Sergey |
| 4 | A check is weakened: a check workflow (runs on pull requests or pushes) loses a job, a step or the workflow itself, or gets a new condition or `continue-on-error` | Sergey |
| 5 | Product behaviour (`spec/features/**`), a data migration, or a decision record (`docs/decisions/**`) | Sergey |
| 6 | The reviewer names an owner decision (below) | Sergey |
| 7 | Otherwise | The AI review and green checks decide |

The AI can only add a reason to ask Sergey, never remove one, so PR text cannot argue its way past him. Each run lists what it found in the job summary ("What the change does"). Tests: [test_escalate.py](scripts/test_escalate.py). Shadow run over the 117 PRs since the reviewer went live: every one of Sergey's 44 real decisions goes to him, against 34 under the old path rule.

Not yet built (design: escalation by effect, 2026-12-22): precedents he confirms once ("this didn't need me") and digest lines for everything that merged without him. Reusing his signature in the twin repo is dropped: the reviewer is one for all products, so there is nothing to approve twice.

### Changes to the escalation rules

Sergey's decision (2026-12-23): a refinement of the rules above need not wait for him when it is proven safe. A PR whose only trust-core change is `.github/ai-review/escalate.py` is not sent to him for rule 2 if `prove_rules.py`, run from `main`, passes:

- every case in `.github/ai-review/escalation-corpus.json` still goes to him: past PRs that were his kind of decision and that the rules sent to him (40 on 2026-12-23; append only);
- every invariant still goes to him: synthetic changes for each signal of rules 1 to 6 (new secret, wider permissions, new trigger, more frequent schedule, third-party action, lost pin, weakened check, trust-core file, spec feature, migration, decision record, gate label, changed screen, owner kind).

The PR's `escalate.py` never runs in the job itself: it runs in a container with no network, no environment and read-only copies of the repositories. The PR is still classified by `main`'s rules, so a loosening cannot vouch for itself, and every other signal still applies. The AI reviewer still escalates a rule change that recognises particular PRs or test cases, adds a new kind of rule or removes a signal. A rule change merged this way gets the label `rules:changed-without-sergey` and a line in his digest with the PR link, where the Revert button undoes it.

Always his, never proven: `prove_rules.py`, the corpus, `trust-core.txt`, `act.sh`, the workflow, the signing code and the rest of the trust core. What the proof cannot show: that a candidate behaves the same on kinds of change that are neither in the corpus nor among the invariants. Tests: [test_prove_rules.py](scripts/test_prove_rules.py). The rules live only in dim-forge, so the proof covers the past cases of every product at once.

By the reviewer's judgement: architecture (new service, storage, queue, external or paid dependency, data flow), what Sergey or users see (UI, dashboard), cost, security and access, decision records, and disputes the two AIs could not settle in 3 rounds.

**An interface change is impossible until Sergey has looked at its before and after pictures and approved it.** Without the pictures there is no review, no card and no merge ([ui-shots.md](ui-shots.md)).

Everything else merges without him: bug fixes, refactors, tests, research and docs that decide nothing, status updates, implementation of already accepted decisions.

## One decision, one press

Between 2026-12-20 and 2026-12-22 Sergey pressed Approve 98 times on 64 PRs. 34 of those were repeats: 23 after red checks, 9 after a conflict with `main`, 2 for other reasons. So:

- **A card appears only when his approval can lead to a merge**: every other check is green and the branch does not conflict with `main`. Otherwise the PR gets `status:changes-requested` and goes to the author agent. A new push takes an old card off until the new commit is reviewed and green.
- **An approval stays valid when only `main` moved.** The workflow compares the approved commit with the new one: every line the PR itself adds or removes, in order, with its file and the heading or function above it. It also compares the before and after pictures of the screens, which the `ui-shots` check retakes against the current `main` on every push: if another PR changed the interface meanwhile, they differ. If the lines and the pictures are all the same, the workflow signs the new commit itself and merges after green checks. The AI review still runs on the new commit first. If any own line or picture differs, the reviewer asks for changes, or Sergey sent the PR back after approving, he decides again.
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

- The workflow runs on `pull_request_target`, so the reviewer and merge rules always come from `main`: the product's `main` for the call and its two files, dim-forge's `main` for everything else. A PR cannot weaken its own review; changing the reviewer is itself escalated.
- The PR's code is checked out read-only into `pr-head/` and never executed by the reviewer job. CI runs it separately as before.
- Only PRs from branches of this repo opened by `pogodin` (the account agents use) or by `dependabot[bot]` are handled. Forks are ignored. Dependabot can't answer review findings or fix red checks: on "changes requested" an agent picks the PR up, or it is closed. Changes that give a workflow more power still go to Sergey.
- The `ai-review` status turns `success` just before the merge call and `error` if the merge fails, so branch protection may require `ai-review`.
- Dependabot updates of action versions (Sergey, dim-forge#88, 2026-12-22) need no exception any more: a version change of an action the workflow already uses is not a gain, unless the action loses its commit pin.
- The repository variable `FACTORY_AGENTS=off` stops the review job (the off switch for all CI agents). While it is off nothing is reviewed, so nothing merges.
- `anthropics/claude-code-action` is pinned to a commit (it runs with our keys); bump it deliberately.
- The merge passes the reviewed commit SHA, so anything pushed after the review cannot slip in.
- Comments are read by author: decision cards and review rounds only from the workflow (`github-actions[bot]`), a send-back only from the owner's account (the dashboard posts as it), and an approval only with a valid signature. Text from any other account on a PR is never treated as a card, a round, a send-back or an approval.
- A new push removes `decision:approved` and the card. An approval counts for the commit it was given for, or for one with the same own changes and pictures (see "One decision, one press"). Known limit: a line moved within the same section of a file is not noticed by that comparison; the AI review of the new commit is the safeguard.
- Agents and Sergey share one GitHub account, so GitHub can't tell who added a label. The dashboard button signs each approval (HMAC of `repo#pr@sha` with `DECISION_SIGNING_KEY`, a secret agents don't have) and the workflow verifies it. A bare label approves nothing, and without that secret the reviewer merges nothing.
- **An approval is for the commit whose card he saw.** Each card names its commit (`<!-- ai-review:card sha=... -->`, first line of the comment). The dashboard shows and signs a card only while that commit is the head of the pull request, and the workflow counts his approval only for the commit of the newest card before it in the comments. Before 2026-12-28 the dashboard signed whatever the head was: on gym-tracker#144 he pressed Approve 15 seconds after a push, under the card of the commit before it, and the new commit merged with no card of its own. Markers count only at the start of a comment, because further down is text the reviewer wrote. A card from before that date names no commit and keeps the old rule until the pull request gets a new card.
- **One run at a time for each pull request, and the run that finds his approval applies it.** A review and the run his press starts share one queue (`concurrency` in the workflow): the press waits for a running review to end and then acts on what it left; a new push cancels both. A review that reaches "escalate" and finds a valid approval of the commit merges in the same run, from what it already knows; it reads nothing back from GitHub. A run his press starts never ends green without a merge: if the pull request is already merged it stops, and if the review of the commit never finished it says so in red, the pull request goes to the author agent to run the review again, and the approval stays. Before 2026-12-28 each of the two could leave the merge to the other, and on gym-tracker#144 both did.

### The reviewer's own identity

The reviewer posts its result twice: as the status `ai-review`, with the job's own token, and as `factory-verdict`, with its own GitHub App. The app can do one thing, write commit statuses. Its private key, `FACTORY_REVIEWER_KEY`, is in the environment `factory`, so GitHub hands it only to runs from `main`. The lock on `main` names the app as the only accepted source of `factory-verdict` ([ruleset](../ops/github/factory-verdict-ruleset.json)).

- The app speaks only about reviews against `main`, and never says "success" for a pull request whose base branch was changed: open a new one instead.
- The lock needs no `factory-verdict` until the ruleset is added, and nothing is posted while the key is missing. So set up in this order: app, key, one pull request that shows the status, ruleset.
- If the app stops working, nothing merges. The log of the `ai-review` job says why; Sergey can switch this one ruleset off, the other lock stays.

## Setup (once per repo)

1. Secrets: see [ops/factory-secrets.md](../ops/factory-secrets.md).
2. `FACTORY_MERGE_TOKEN` and `DECISION_SIGNING_KEY` are both required. Without one of them the reviewer stops, writes "Set-up: ... is missing" to the pull request's status and merges nothing. It never falls back to the job's own token: merges made with that token start no workflows on `main`, so nothing would be deployed or built.
3. Labels: `needs-decision`, `decision:approved`, `status:changes-requested` (`factory/scripts/sync-labels.sh`).
4. The reviewer lives only here. A product has its own `.github/workflows/ai-review.yml` with the same `pull_request_target` trigger, one job **named `ai-review`** (`act.sh` finds its own checks by that name) with the permissions listed in [ai-review.yml](../.github/workflows/ai-review.yml), and one line: `uses: pogodin/dim-forge/.github/workflows/ai-review.yml@main`. Under `secrets:` it names `CLAUDE_CODE_OAUTH_TOKEN`, `FACTORY_MERGE_TOKEN`, `DECISION_SIGNING_KEY` and `FACTORY_REVIEWER_KEY`. The values of the last three are in its environment `factory`, and [GitHub leaves them empty when the caller does not name them](https://github.com/actions/runner/issues/4453). Example: [gym-tracker](https://github.com/pogodin/gym-tracker/blob/main/.github/workflows/ai-review.yml).
5. A product keeps two required files in `.github/ai-review/`, read from its `main`: `trust-core.txt` (what always goes to Sergey; it must list `.github/ai-review/**` and `.github/workflows/ai-review.yml`) and `reviewer-notes.md` (what the reviewer must know about this product; it is added after the common [instructions](../.github/ai-review/reviewer-prompt.md)). Without either file the review fails and nothing merges.
6. A third file there, `expected-checks.txt`, lists the workflows that must start on every pull request into `main`. A check that never started is not red, so without the list nobody notices it. If one has not started within 10 minutes, the reviewer does not merge and names it. List only workflows without a `paths` filter. Without the file this is not checked.

7. The reviewer's app: install it on the repository, add `FACTORY_REVIEWER_KEY` to the environment `factory` and the app's number as the repository variable `FACTORY_REVIEWER_APP_ID`. When a pull request shows `factory-verdict`, put that number into [the ruleset](../ops/github/factory-verdict-ruleset.json) and import it (Settings, Rules, Rulesets, New ruleset, Import).

## One reviewer, every product

A change merged here works in every product from its next review on, so one approval is enough. The other side: a mistake here stops merging everywhere. So each change of the reviewer is followed by [one harmless pull request](drills.md#after-a-change-to-the-reviewer) in a product, which must merge by itself. The fix is then made here, and if the reviewer cannot merge its own fix, Sergey switches the lock on `main` off for one merge (repository Settings, Rules).
