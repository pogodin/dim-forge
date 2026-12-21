# Instructions for agents in dim-forge

## Language
- **Everything on GitHub is in English**: code, comments, docs, commit messages, PR titles and descriptions, PR comments, review output, issue text, labels. Other developers must be able to join or fork.
- Russian is only for talking to Sergey in chat, and for UI text he reads (dashboard, `factory/status.json`). The AI reviewer posts English on GitHub and keeps `_ru` copies in its hidden JSON for the dashboard.

## Merging
- Never merge your own PR and never enable auto-merge. The `ai-review` workflow reviews and merges (see `factory/review-policy.md`).
- Never add the `decision:approved` label. On `status:changes-requested`, fix and push to the same branch.
- Changes to `.github/`, `factory/review-policy.md`, `factory/pipeline.yaml`, `factory/gates.md` always go to Sergey. Don't touch them in a PR that should merge on its own.
- Write honest, specific PR descriptions: the reviewer and Sergey's decision card are built from them.

## Records
- Decisions: `docs/decisions/NNNN-*.md`. Setup stories with pitfalls: `docs/playbooks/`.
- Update `factory/status.json` in the same PR when project status changes.
