---
name: testing-a-change
description: Which tests a change needs and how to prove they work. Use when building or changing product behaviour, fixing a bug, or writing or editing a test or scenario in any product repository.
---

# Testing a change

Accepted by the developer on 2026-12-23. Reasons, measurements and rollout: [testing across the development cycle](../../../docs/design/product-testing-framework.md).

**A test counts only when it was seen to fail on a broken app.** Naming a rule in a test proves nothing.

## The path

1. **Read the rule** in the product's `spec/features`. New or changed behaviour needs the developer's yes first; a test does not.
2. **Split it into cases**: one short statement for each clause that can break separately. "A workout can be restored or deleted forever" is two cases.
3. **Pick the cheapest level that can see the case** (table below).
4. **Write the test, then the code**, in the same pull request.
5. **Plant a break**: change one line of the app so that this case is false, and run the test. It must fail. Undo the break and record it with the case where the product has a proof map.
6. **A bug found by a person or an audit** becomes a case, with that bug as its planted break.

## Levels

| What the case is about | Level | Not here |
|---|---|---|
| A calculation, a table of examples, merging | Logic: unit test | Screens through imitations, copies of markup |
| Server, database, migrations, two devices | Integration | What a user taps |
| Anything a user does or sees | **Flow**: a scenario file on the real screens with real storage | Tables of edge cases, looks |
| App killed and reopened, back button, keyboard, notifications | Device: the same scenario format on an emulator | Rules a browser can show |
| The installed file with real sign-in | Release check | Feature coverage |

A rule that a user can see or do needs at least one flow or device case. Keep logic out of screens: put it where a unit test can reach it.

## Writing a flow

- One journey per file. Name the cases it proves in the first comment, and only those it really checks.
- **Read the result back** from another screen or after a reload. A message such as "Saved" is not a result.
- Make sure the expected value was not already on the screen before the action.
- Find elements by the ids the product documents. Add an id rather than match a position.

## Planting a break

- Narrow: it makes this case false and leaves the rest of the app working. Turning off a whole screen proves nothing.
- Plausible: the kind of mistake a real change could make, such as a wrong unit, a wrong branch or a call that is missing.

## What is free and what goes to the developer

| Change | Who |
|---|---|
| Add a case, scenario, assertion or break | You |
| Edit a scenario | You, if it still fails on its planted breaks |
| Remove a case or scenario whose rule still exists; lower its level; move it to "by hand" or "known gap"; lower a coverage floor | the developer |

Until a product's CI enforces a line of this table, follow the stricter of the two: the table or its CI.

## Before you open the pull request

- Run the tests and say in the description which cases you added and that you saw them fail.
- Fixed a defect that was on `main`? Its `problem` issue holds the four ledger lines, and the description says `Fixes problem #N`; otherwise `Not a defect: <reason>` ([the ledger](../../../factory/problems.md#the-ledger)).
- Screens changed but behaviour did not? Write `No spec impact: <reason>`. The reviewer checks the reason.
- Never loosen an assertion, raise a timeout or add a retry to get green. Find the cause.
