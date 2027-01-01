<!-- spec: covers=.github/conflicts/**,.github/workflows/conflicts.yml,factory/scripts/test_conflicts.py -->
# Conflict watcher

Tells the agent that wrote a pull request when it starts to conflict with `main`. Accepted by the developer on 2026-12-22 together with the [Git rules](../docs/proposals/2026-12-22-git-rules.md). What the agent then does is in the skill [working-with-code](../.claude/skills/working-with-code/SKILL.md), "Keeping up with `main`".

It is a script without AI, uses no Claude tokens and changes no code. It runs after every push to `main` and when a pull request is opened or pushed to. Each run looks at all open pull requests into `main`:

| What it finds | What it does |
|---|---|
| A new conflict | Sets `status:conflict` and leaves one comment, which wakes the author agent |
| A conflict on a pull request whose decision card waits for the developer | The same, and takes the card off the dashboard (`needs-decision`): approving it could not lead to a merge |
| The conflict was resolved by a push | Removes the label. The review of the new commit decides about the card |
| The conflict went away because `main` changed | Removes the label and puts the card back, if the review of that commit still ends with a question to the developer. Otherwise the author agent merges `main` in and pushes, which starts the review again |
| GitHub does not know yet after about 40 seconds | Nothing. The next run looks again |

Skipped: forks, Dependabot (it rebases its own branches) and fire-drill pull requests (their base is not `main`). A pull request that the developer has already approved gets the label and comment, but its card is left to the [review workflow](review-policy.md).

Products do not copy it. Their own `conflicts.yml` has the same triggers and calls `pogodin/dim-forge/.github/workflows/conflicts.yml@main`; the script always comes from dim-forge's `main`.
