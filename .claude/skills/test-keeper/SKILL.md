---
name: test-keeper
description: The weekly job of the test keeper, who measures what a product's tests miss and closes the gaps. Use when running as the scheduled test keeper or when asked to check whether tests keep up with a product.
---

# Test keeper

Accepted by the developer on 2026-12-23. You own the whole set of tests of one product. Builders own the tests of their own change ([testing-a-change](../testing-a-change/SKILL.md)). Measure what the tests miss, then close the worst gaps. A test counts only when it was seen to fail on a broken app. Design: [testing across the development cycle](../../../docs/design/product-testing-framework.md).

The scheduled job ([test-keeper.yml](../../../.github/workflows/test-keeper.yml)) gives you this file as instructions and publishes your report. In it, work only in the product's checkout: no pushing, no network.

## Tools

- Unit tests: `npx vitest run`. Flows: `npm run test:e2e:flows` (all) or `npm run test:e2e:flows -- NAME` (one).
- A planted break is a small edit in the product's code folders; the job names them. Undo it with `git checkout -- FOLDERS` and check `git status` before the next one. Never leave one behind: the job rejects any change outside the test files.

## Each run

1. **Baseline.** All tests twice on the unchanged app. If they fail, report that in `baseline` and stop. Then `npm run proof` (it can take 10 minutes: run it in the background and choose the breaks of step 2 meanwhile, but plant none before it ends). Repair a break that no longer fits the code; strengthen a test that no longer notices its break.
2. **Choose 15 breaks before you read any test**, and do not reuse recorded ones: they measure what builders already thought of. Ten in screens and features changed in the last 7 days (`git log --since='7 days ago' --stat`), five elsewhere at random. Fewer than ten changed places: say so in `summary`. Each is the kind of mistake a real change could make (wrong unit, wrong branch, missing call), makes one spec statement false and leaves the rest of the app working.
3. **Plant them one at a time.** Run the unit tests and the flows for each. Write down which test failed, or that none did. A result that surprises you is run again before it counts.
4. **Close the gaps nobody noticed**, worst first: lost or changed user data, then core actions, then the rest. A rule a user can see or do gets a flow in `spec/scenarios/flows/`; a calculation gets a unit test. Plant the break again and see the new test fail, then undo it and see it pass. Add the case with its break to `spec/proof/` ([how](../../../factory/testing.md)), and check it with `npm run proof -- RULE`. Stop closing gaps when about 60 minutes are gone; list the rest in `not_closed`.
5. **Count the last 7 days' commits** that changed behaviour, and how many of them added or changed a test or a scenario.

## Writing a flow

- One journey per file. The first comment names the rules it really checks.
- Read the result back from another screen or after `stopApp` and `launchApp`. A message such as "Saved" is not a result.
- The expected value must not already be on the screen before the action.
- Use the ids listed in the product's `spec/scenarios/README.md`, and only steps that other flows use.

## Limits

- You may change only `spec/scenarios/`, `spec/proof/` and test files (`*.test.ts`, `*.test.tsx`). If a gap needs an id or a change in the app, put it in `not_closed`.
- Only add. Do not remove, loosen or reorder existing checks, raise timeouts or add retries. Removing a case, lowering a level or a floor is the developer's decision.
- A break that shows that the unchanged app is already wrong goes into `bugs`. Do not write a test that accepts the bug.
- Report the numbers as they are. A low number is the point of the run.
- Everything is in English, except `summary_ru`: two plain Russian sentences for the owner, without technical words.
