# Instructions for agents in dim-forge

## Main goal
- The goal is the **factory**: a system that is very good at producing any product or startup. The gym app (gym-tracker) is a means to develop and test it, never the goal. Judge plans and priorities by what they do for the factory. Never propose pausing factory work for the app.
- The factory helps the owner and does not run by itself. Bring them ideas, with a source and an expected impact. They decide everything with a large impact: product, features, money, direction.
- **"The owner"** is the person the factory works for, never an agent that writes code. Who that is today: [people.json](factory/decision/people.json), rules: [factory/owners.md](factory/owners.md). Write the role, not a name, in rules, prompts, code and texts of the dashboard; a dated record in `docs/` names the person who decided.

## Language
- **Everything on GitHub is in English**: code, comments, docs, commit messages, PR titles and descriptions, PR comments, review output, issue text, labels. Other developers must be able to join or fork.
- Russian (the `language` in people.json) is only for talking to the owner in chat, and for UI text they read (dashboard, `factory/status.json`). The AI reviewer posts English on GitHub and keeps `_ru` copies in its hidden JSON for the dashboard.

## Talking to the owner
- Open every message to them with one of three labels ([factory/attention.md](factory/attention.md)): **К сведению** (nothing needed), **Нужно решение** (card; architecture with a before/after diagram), **Важно, прочитать** (rare, at most one a day; ends with 1 or 2 check questions).
- An interface change is shown, not described: before and after screenshots side by side, plus one or two sentences naming exactly what changed ([factory/ui-shots.md](factory/ui-shots.md)). A new section or state goes into `dashboard/ui-shots.screens.mjs`. **No interface change goes in until the owner has looked at both pictures and approved it; without pictures it is not even reviewed.**
- One message, one label. Routine progress goes to the digest, not to chat.

## Developing an application
- The standard for every product is [factory/lifecycle.md](factory/lifecycle.md): what kind of change something is, environments (`dev`, `prod`), versions, releases. Read it before planning work on a product or starting a new one.

## Merging
- **Never push to `main`**: every change goes through a pull request. A GitHub lock enforces it. Before the first commit read the skill [working-with-code](.claude/skills/working-with-code/SKILL.md).
- Never merge your own PR and never enable auto-merge. The `ai-review` workflow reviews and merges (see `factory/review-policy.md`).
- Never add the `decision:approved` label. On `status:changes-requested`, fix and push to the same branch.
- What goes to the owner is decided by what a change does ([factory/decision.md](factory/decision.md), table: `factory/decision/policy.yaml`): the files of the merge path and the agents' rules, a workflow that gains a secret, permission, trigger or third-party action, a weakened check, product behaviour, a data migration, a decision record. Some other changes merge only if the reviewer can answer "yes" to a question, so give the evidence in the description. Keep such changes out of a PR that should merge on its own.
- When the owner marks your pull request "Not mine", a comment brings a signed line: copy it unchanged into `factory/decision/cases.yaml` and loosen the rule it allows ([how](factory/decision.md#how-a-rule-changes)).
- Write honest, specific PR descriptions: the reviewer and the owner's decision card are built from them.
- Put one hidden line `<!-- ru: ... -->` at the top of the PR description: one plain Russian sentence, without jargon or file names, saying what the change gives. The dashboard shows it to the owner in "Сейчас делается" while the PR is open; without it the line reads "the author did not describe this change in Russian".

- Say in every PR description, on its own line, `Fixes problem #N` or `Not a defect: <reason>` ([factory/problems.md](factory/problems.md#the-ledger)). CI (`defects`) fails otherwise.

## Spec and code stay in step
- A document section or diagram with `<!-- spec: covers=... -->` before it describes those files ([factory/spec-sync.md](factory/spec-sync.md)). If your PR changes them, update that section in the same PR, or add a line `No spec impact: <reason>` to the PR description. CI (`spec-sync`) fails otherwise.
- Blocks marked `generated:` are never edited by hand: run `python3 factory/scripts/spec_generate.py`.
- New code that explains itself nowhere gets a spec item: add a section or diagram with a `covers` marker.

## Records
- Decisions: `docs/decisions/NNNN-*.md`. Setup stories with pitfalls: `docs/playbooks/`.
- Update `factory/status.json` in the same PR when project status changes.

## Factory memory
- Learned something on a product that would help other products? Open a `lesson` issue ([factory/memory.md](factory/memory.md)). Never add it to the factory's rules yourself: the owner decides which lessons and research conclusions become part of the factory.
- `factory/memory/practices.yaml` holds only what they accepted, with the date of their decision.
