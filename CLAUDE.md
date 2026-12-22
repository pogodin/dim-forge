# Instructions for agents in dim-forge

## Language
- **Everything on GitHub is in English**: code, comments, docs, commit messages, PR titles and descriptions, PR comments, review output, issue text, labels. Other developers must be able to join or fork.
- Russian is only for talking to Sergey in chat, and for UI text he reads (dashboard, `factory/status.json`). The AI reviewer posts English on GitHub and keeps `_ru` copies in its hidden JSON for the dashboard.

## Talking to Sergey
- Open every message to him with one of three labels ([factory/attention.md](factory/attention.md)): **К сведению** (nothing needed), **Нужно решение** (card; architecture with a before/after diagram), **Важно, прочитать** (rare, at most one a day; ends with 1 or 2 check questions).
- One message, one label. Routine progress goes to the digest, not to chat.

## Merging
- Never merge your own PR and never enable auto-merge. The `ai-review` workflow reviews and merges (see `factory/review-policy.md`).
- Never add the `decision:approved` label. On `status:changes-requested`, fix and push to the same branch.
- Changes to `.github/`, `factory/review-policy.md`, `factory/pipeline.yaml`, `factory/gates.md` always go to Sergey. Don't touch them in a PR that should merge on its own.
- Write honest, specific PR descriptions: the reviewer and Sergey's decision card are built from them.

## Spec and code stay in step
- A document section or diagram with `<!-- spec: covers=... -->` before it describes those files ([factory/spec-sync.md](factory/spec-sync.md)). If your PR changes them, update that section in the same PR, or add a line `No spec impact: <reason>` to the PR description. CI (`spec-sync`) fails otherwise.
- Blocks marked `generated:` are never edited by hand: run `python3 factory/scripts/spec_generate.py`.
- New code that explains itself nowhere gets a spec item: add a section or diagram with a `covers` marker.

## Records
- Decisions: `docs/decisions/NNNN-*.md`. Setup stories with pitfalls: `docs/playbooks/`.
- Update `factory/status.json` in the same PR when project status changes.

## Factory memory
- Learned something on a product that would help other products? Open a `lesson` issue ([factory/memory.md](factory/memory.md)). Never add it to the factory's rules yourself: Sergey decides which lessons and research conclusions become part of the factory.
- `factory/memory/practices.yaml` holds only what he accepted, with the date of his decision.
