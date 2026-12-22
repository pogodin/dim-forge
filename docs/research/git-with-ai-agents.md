# Rebase or merge: how agents should bring a pull request up to date

Research date: 2026-12-22. Asked by Sergey: when `main` moved and a pull request conflicts, should the agent rebase or merge, and who decides that? Accepted rules: [Git rules](../proposals/2026-12-22-git-rules.md).

## Short answer

- **Before the first push: rebase.** The commits are private and nothing is lost.
- **After the pull request is open: merge `main` into the branch.** Do not rewrite commits that were already reviewed.
- **The history of `main` is the same either way.** Both repositories allow only squash merges, so a pull request always lands as one commit. The usual reason to rebase, a straight and clean history, is already covered.
- **The choice between them would not have saved much work here.** Most of the cost came from generated files that conflict every time, and from approvals lost after an update.

## What happened in our repositories

Measured on 2026-12-22 on the pull request branches of dim-forge and gym-tracker. Every merge of `main` into a branch was replayed with `git merge-tree` to see whether it had conflicted.

| Question | Result |
|---|---|
| Updates that had a real conflict | 23, on 15 pull requests |
| Of those, with a conflict in a generated file | 12 (`docs/spec-trace.md` 10, the module diagram 2) |
| Of those, where Sergey had already approved the commit before the update | 10. A push drops the approval, so he has to look again |
| The same 23 updates replayed as a rebase | 20 stop once, like the merge. 3 stop two or three times. None stops less often |
| Pull requests that landed while `main` had already moved on | 53 of the 101 that could be compared |

Limits of these numbers: in the rebase replay every stop was resolved automatically with the branch's version, so the count of later stops is approximate. One more update (dim-forge#19) could not be replayed as a merge and is left out. The sample is two days of work in two repositories.

`docs/spec-trace.md` is no longer committed (gym-tracker#73), so the largest source of conflicts is already gone.

**What was missing on that day:**

- No written rule said whether to rebase or merge, so each agent chose (fixed by the rules above).
- Nobody is told when a pull request starts to conflict. It shows only when the merge fails after an approval, or when a check never starts: GitHub does not run `pull_request` workflows while there is a conflict [1].

## What others say

| Source | Position |
|---|---|
| Git manual [2] | Rewriting a branch that others have based work on "is a bad idea" |
| Atlassian [3] | Rebase private work. Once the pull request is open, bring in changes with `git merge` |
| LLVM, squash merges only, like us [4] | Avoid rebase and force push during review: old comments lose their context. Allows a rebase when it is needed, and advises one after approval, before landing |
| Julia Evans, on what goes wrong with rebase [5] | The same conflict can come back for every commit; reviewers cannot see what is new; work can be lost |
| GitHub [6] | Offers both. Advises updating early to catch conflicts and failing tests |
| Organ, a team running many coding agents [7] | Update only when there is a real conflict, not because the branch is behind. They do use rebase for it |
| Codex CLI guide [8] | The opposite view: rebase often, before every push, but never force-push a shared branch |

Conflicts are normal for agents: a study of 107,000 agent pull requests replayed the merges and found conflicts in 27.67% of them [9].

## Why merge fits this factory

1. **Reviews and approvals belong to a commit.** The reviewer reads the same pull request for up to three rounds. With a merge, earlier commits stay and the update is one separate commit. With a rebase, all commits are new.
2. **No force push, so nothing can be overwritten.** An agent's session can be restarted and continue on the same branch from another machine. A normal push fails safely if the branch has something newer.
3. **One stop for conflicts, not one per commit.**

**What we give up:** a branch under review contains extra "merge main" commits. They disappear in the squash.

Sergey's approval does not depend on this choice. On the day of the research any push dropped it. Since dim-forge#104 it is kept when the pull request's own lines are the same after the update, by merge or by rebase.

## A merge queue is not available

GitHub's merge queue tests each pull request together with the newest `main` before landing it. It exists only for repositories owned by an organization, and for private ones only on Enterprise Cloud [10]. Ours belong to a personal account.

## Sources

1. https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows
2. https://git-scm.com/docs/git-rebase/2.27.0
3. https://www.atlassian.com/git/tutorials/merging-vs-rebasing
4. https://llvm.org/docs/GitHub.html
5. https://jvns.ca/blog/2023/11/06/rebasing-what-can-go-wrong-/
6. https://docs.github.com/en/pull-requests/how-tos/create-pull-requests/keeping-your-pull-request-in-sync-with-the-base-branch
7. https://organ.app/en/blog/ai-agent-pull-request-merge-conflicts
8. https://codex.danielvaughan.com/2026/07/09/agentic-pull-requests-merge-reject-conflict-data-codex-cli-auto-review-agents-md-pr-workflow/
9. https://arxiv.org/abs/2604.03551
10. https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/merging-a-pull-request-with-a-merge-queue
