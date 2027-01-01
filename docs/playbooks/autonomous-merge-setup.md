# Playbook: PRs that merge themselves (two-AI review)

A log of how we set up autonomous merging in dim-forge and gym-tracker on 2026-12-20/21, what broke, and how to do it in one pass next time. Written to reuse in new repos and to share with others.

Decision: [0004](../decisions/0004-autonomous-merge.md) · Policy: [review-policy.md](../../factory/review-policy.md) · Secrets: [factory-secrets.md](../../ops/factory-secrets.md)

## Result

- Author agent opens a PR → a separate Claude session in GitHub Actions reviews it → **approve** merges it automatically after CI, **changes** sends it back to the author, **escalate** puts a "Было / Стало / Зачем / Trade-offs / Альтернативы" card on the dashboard for the developer.
- First fully automatic merges: dim-forge#7 (05:51 UTC) and gym-tracker#11 (06:01 UTC) on 2026-12-21: verdict approve, merged by the workflow, nobody touched GitHub.
- The developer's effort: ~30 minutes in total, mostly secrets and repo settings, plus 6 manual merges of the setup PRs themselves.

## Timeline

| When (UTC) | What happened |
|---|---|
| 12-20 18:50 | The developer: "all PRs should merge without me; I only approve direction changes, shown as before/after, ideally on a dashboard". |
| 12-20 19:00 | Built `ai-review.yml` + `act.sh` + reviewer prompt in both repos (dim-forge#6, gym-tracker#6). The developer asked to rename "Риски" to "Trade-offs" (risks live inside trade-offs). |
| 12-20 23:29 | The developer merged both by hand (the reviewer cannot review its own introduction). |
| 12-20 23:30 | First runs failed: secret `CLAUDE_CODE_OAUTH_TOKEN` missing. Status hung on "in progress" because the verdict step was skipped after the failure. |
| 12-20 23:45 | Dashboard decision cards + signed approvals (dim-forge#8, gym-tracker#8); verdict step now runs `if: always()` so failures show as `error`. |
| 12-21 05:40 | The developer added the token to both repos. Runs still failed: **"Invalid OIDC token"**. |
| 12-21 05:45 | Fix: pass `github_token` to claude-code-action. Proved on the branch with a temporary `pull_request` self-test, then merged by hand (dim-forge#9, gym-tracker#10). |
| 12-21 05:45 | gym-tracker runs ended in **startup_failure** (0 jobs). "Allow all actions" did not help. Cause: GitHub blocks `pull_request_target` in public repos by default since 2026-12-02. |
| 12-21 05:51 | dim-forge#7 (agent's status update) reviewed and auto-merged: first live success. |
| 12-21 06:00 | The developer created an Actions policy allowing `pull_request_target` for `ai-review.yml`. Next PR (gym-tracker#11) reviewed and auto-merged. |

## Pitfalls and fixes

1. **The reviewer runs from `main`.** `pull_request_target` uses the workflow file on the default branch, so a PR can't weaken its own reviewer. Consequence: every change to the reviewer itself must be merged by hand (or approved as an escalation once the reviewer works). Verify fixes on the branch first with a temporary `on: pull_request` copy, then delete it before merge.
2. **`Invalid OIDC token`** from `anthropics/claude-code-action@v1`: without `github_token`, the action tries to swap an OIDC token for a Claude GitHub App token. Fix: `github_token: ${{ github.token }}`. It is not an Anthropic auth problem, even though it looks like one.
3. **`startup_failure` with zero jobs in a public repo**: GitHub blocks `pull_request_target` there by default since 2026-12-02 ([changelog](https://github.blog/changelog/2026-11-02-pull_request_target-blocked-by-default-december-2)). Private repos are not affected. Fix: Settings → Actions → **Policies** → New policy:
   - Enforcement status: **Active** (the form starts at Disabled);
   - Target: paths `.github/workflows/ai-review.yml` and `.github/workflows/conflicts.yml`;
   - **Restrict actors: off** (on with an empty list blocks everyone, you included);
   - **Restrict events: on**, allow only `pull_request_target`, `push` and `workflow_dispatch` (`conflicts.yml` also starts on the last two).
   When a private repository becomes public, create the policy at once: pull requests updated before it exists get `startup_failure` and need another push (dim-forge, 2026-12-23).
   Diagnosis trick: a `pull_request` copy of the same file started fine, which isolated the event type as the cause.
4. **A failed reviewer step must still report.** Without `if: always()` on the verdict step, the PR status stays "AI review in progress" forever and the author agent waits.
5. **Merging with `GITHUB_TOKEN` has two limits.** It may not be able to merge a PR that changes `.github/workflows/*` ("refusing to allow a GitHub App to create or update workflow ... without `workflows` permission", seen on gym-tracker#26, although gym-tracker#122 went through on 2026-12-24), and its merges don't fire `push` workflows (e.g. dashboard deploy, APK build). Fix: set `FACTORY_MERGE_TOKEN`, a fine-grained personal token with Contents, Pull requests, Issues, Actions and **Workflows** read/write. It is required: without it the reviewer stops.
6. **One GitHub account for agents and the developer.** GitHub can't tell who added a label, and the developer can't "Approve" PRs their own account opened. Approvals are therefore signed by the dashboard (HMAC with `DECISION_SIGNING_KEY`, which agents don't have) and verified by the workflow. A separate bot account would remove this workaround.
   Since 2026-12-31 the reviewer has an identity of its own, the GitHub App `dim-forge-reviewer` ([review policy](../../factory/review-policy.md#the-reviewers-own-identity)).
7. **Agents can't set or read secrets** and can't see some repo settings. Put every secret in one list ([factory-secrets.md](../../ops/factory-secrets.md)) and ask once, with a diagram of what each key is for, before asking.
8. **Tokens: grant with headroom.** The developer prefers one fine-grained token with the permissions we'll soon need (Contents, Issues, Pull requests, Actions) over recreating narrow tokens.
9. **Branch protection and auto-merge are not available for private repos on GitHub Free**, so the workflow merges by API instead of relying on GitHub's auto-merge. It passes the reviewed commit SHA, so a later push can't slip in.

## Checklist for a new repo

1. Add the calling `.github/workflows/ai-review.yml`, and `.github/ai-review/reviewer-notes.md`, and the product's `areas` in dim-forge's `factory/decision/policy.yaml`: [review policy, Setup](../../factory/review-policy.md#setup-once-per-repo), points 4 and 5. Do the same for `conflicts.yml` and `ui-shots-refresh.yml`. Nothing is copied.
2. Labels: `factory/scripts/sync-labels.sh owner/repo`.
3. Secrets: `CLAUDE_CODE_OAUTH_TOKEN` (the reviewer passes only this one: when `ANTHROPIC_API_KEY` is also passed, Claude Code uses the API key instead), `DECISION_SIGNING_KEY` (same value everywhere), `FACTORY_MERGE_TOKEN` (with Workflows permission), `FACTORY_REVIEWER_KEY` (the reviewer's app). The calling `ai-review.yml` names all four. The values of the last three go into the environment `factory`, limited to `main` ([factory-secrets.md](../../ops/factory-secrets.md)).
4. Public repo: the Actions policy from pitfall 3.
5. Repo settings: squash-only merges, "Automatically delete head branches".
6. Merge the setup PR by hand, then open a docs-only PR and watch it auto-merge.
7. Add the repo to `REPOS` in the dashboard functions if its decisions should show there.
8. The reviewer's app: point 7 of [Setup](../../factory/review-policy.md#setup-once-per-repo). Import its ruleset last, after a pull request has shown `factory-verdict`: with the ruleset on and the key missing, nothing merges.

What the owner needs for step 8, found out on 2026-12-31 (about 15 minutes for two repositories):
- `github.com/settings/apps/new?name=...&public=false&webhook_active=false&statuses=write` opens the app's form already filled in.
- On a Mac, `pbcopy < ~/Downloads/<app>*.pem` copies the key without opening the file. The same key goes into every repository; then delete the file.
- Name every button in the instructions, down to the last "Install", "Add secret" and "Create", with a direct link for each repository.
- A review that is already running does not see a key added meanwhile. Start a new one.

10. **A PR that waits for the developer can go stale.** If `main` moves while an escalated PR waits, the merge after approval fails on a conflict. The author must merge `main` in, and the push resets the approval, so the developer approves twice (seen on dim-forge#21). Keep escalated PRs small and fast, and avoid parallel edits to the same files.
11. **A failed merge after approval used to be a dead end.** gym-tracker#26 changed `.github/workflows/`, which `GITHUB_TOKEN` cannot merge. The status was already "Approved by Sergey", so a re-run refused it as "not an escalation" and the dashboard still showed the card as approved with no buttons. Fix: a failed merge or failed checks now set a failure status and remove `decision:approved`; the dashboard shows the buttons again, and a second Approve retries the merge if the dashboard signature for that commit is valid. `FACTORY_MERGE_TOKEN` (with Workflows permission) removes the cause.
12. **AI steps work by hand and fail on schedule.** A scheduled run belongs to `github-actions[bot]`, and claude-code-action answers "Workflow initiated by non-human actor". Name that one bot in `allowed_bots`. Never use `*` in a public repository. When testing a scheduled workflow, a manual run proves nothing about this.
13. **Superseded check runs blocked approved merges.** When a workflow runs again for the same commit (spec-sync re-runs after a PR description edit), GitHub keeps the old failed check run next to the new green one. `wait_for_ci` counted both, so a valid approval was refused with "Checks failed: check" (gym-tracker#50). Fix: for Actions, only the latest workflow run per workflow counts (matched via its check suite). Grouping by check name alone is wrong, because `ci` and `spec-sync` both name their job `check`.
14. **Dependabot PRs are refused by claude-code-action** unless the step sets `allowed_bots: 'dependabot[bot]'` ("Workflow initiated by non-human actor"). Secrets were not the problem: `pull_request_target` runs from main get Actions secrets.
15. **The owner pressed Approve on the same card again and again.** Cards were shown while other checks were still running or already red, so the approval failed and the card came back (gym-tracker#64: six presses on one commit whose `spec-guard` was red from the start). Fix: the card waits for green checks and no conflict, failures after Approve go to the author agent, and an approval is carried over when only `main` moved ([review policy](../../factory/review-policy.md), "One decision, one press"). This replaces the "Approve again" part of pitfalls 10 and 11. Checked on ten real merges of `main` into approved or waiting PRs: two had exactly the same own changes. In the others the agent had also changed the PR's own lines, or a generated file had changed (gym-tracker no longer commits it, #73). So waiting for green checks removes most repeats; the carry-over removes some.
