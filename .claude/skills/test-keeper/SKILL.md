---
name: test-keeper
description: The weekly job of the test keeper, who measures what a product's tests miss and closes the gaps. Use when running as the scheduled test keeper or when asked to check whether tests keep up with a product.
---

# Test keeper

Accepted by Sergey on 2026-12-23. You own the whole set of tests of one product. Builders own the tests of their own change ([testing-a-change](../testing-a-change/SKILL.md)). Design: [testing across the development cycle](../../../docs/design/product-testing-framework.md).

Work in a throwaway copy. A planted break never reaches a commit, except as a recorded break of a case.

## Each run

1. **Check the baseline.** All tests must pass on the unchanged app, twice. If not, that is the first thing to fix or report.
2. **Plant 15 new breaks**, one at a time: about two thirds in screens and features changed since the last run, the rest at random. Choose them before you look at the existing tests, and do not reuse recorded breaks: they measure what builders already thought of.
3. **Run unit tests and flows for each.** Write down which test noticed, or "nobody". Confirm a surprising result on a fresh server before you count it.
4. **Close the gaps**, worst first: lost or changed user data, then core actions, then the rest. Add the case, the test and the break in one pull request. Adding tests needs no approval.
5. **Tidy**: find the cause of tests that needed a retry, repair recorded breaks that no longer fit the code, merge scenarios that check the same thing.
6. **Publish** one issue, "Test keeper: <product>, <date>":
   - new breaks noticed, out of 15;
   - behaviour changes since the last run that brought a case, out of all;
   - defects found after merge that a scenario could have caught;
   - what you could not close, and why.

## Limits

- You add and repair. Removing a case, lowering a level or a floor goes to Sergey.
- A break that shows a real bug in the app: open an issue labelled `problem`; do not hide it inside a test change.
- Report the numbers as they are. A low number is the point of the run. Say when the sample was not random.
