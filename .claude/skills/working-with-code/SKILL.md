---
name: working-with-code
description: Rules for changing code in the factory's repositories. Use before the first commit, push or pull request in dim-forge or any product repository.
---

# Working with code

Only rules Sergey accepted, or that an accepted decision already contains. Add one only after he said yes, with the date.

## Getting a change in

1. **Never push to `main`.** Every change, however small or urgent, goes through a pull request from your own branch.
   - In dim-forge GitHub does not enforce this: the repository is private and Sergey chose a written rule over a paid plan (2026-12-22). So it holds only because you follow it.
   - In products a free GitHub lock on `main` enforces it (2026-12-22). A new product gets the lock during setup, from `ops/github/protect-main-ruleset.json`; adjust the names of the required checks to its CI.
2. **Never merge your own pull request**, enable auto-merge or add `decision:approved`. The `ai-review` workflow reviews and merges ([review policy](../../../factory/review-policy.md)).
3. **Never weaken a check to get it green.** Do not skip, delete or loosen a test. Fix the cause, or say why the test is wrong.

A deliberate conflict to test the conflict watcher.

## Before you open it

- Run the repository's tests, linter and build, and say in the description what you ran and what you did not.
- Update the documents that describe the code you changed ([spec sync](../../../factory/spec-sync.md)).
- Everything on GitHub is in English.

## Changing a database or synced data (2026-12-22)

Old and new versions run at the same time. Full reasoning: [database versioning](../../../docs/proposals/2026-12-22-database-versioning.md).

- Every change is a new numbered migration in the same pull request as its code. Never edit a merged one.
- Add first, remove in a later release. The previous version of the code must work on the new database. New fields are optional.
- A rollback returns the code and leaves the database. Do not write undo scripts.
- Deleting users' data, or a field that stores it, is a separate change that Sergey approves.

## Changing an interface (2026-12-22)

- No interface change goes in until Sergey has looked at its before and after pictures and approved it. Without the pictures it is not reviewed at all ([before/after screenshots](../../../factory/ui-shots.md)).
- A new screen, dialog or state goes into the screens config in the same pull request. If the pictures can't show it, first make that possible.

## Dependencies and keys (2026-12-22)

- Third-party CI components are pinned to a full commit hash with the version in a comment. No `curl | bash`.
- No keys or passwords in code, logs or pull requests. Sergey enters keys himself.

## Testing

- Test automatically and add the check to CI as a regression test. Ask Sergey to check by hand only when it cannot be automated, and say why (2026-12-22).

## After it merges

- Learned something that would help other products? Open a `lesson` issue ([factory memory](../../../factory/memory.md)). Sergey decides whether it becomes a rule.
