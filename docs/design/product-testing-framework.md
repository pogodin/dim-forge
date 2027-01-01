# Testing across the development cycle

Status: **accepted** by the developer on 2026-12-23, as a whole. Section 12 says what is built.
Design by the Fable model, checked and simplified in one place (section 5). Evidence: [test gaps in gym-tracker](../research/test-gaps-gym-tracker.md). Tools: [product testing technologies](../research/product-testing-technologies.md).

## 1. The problem

The developer asked who maintains the scenarios and suspected that they lag behind the app. They do. 35 features were broken one at a time, chosen where a gap was suspected; the scenarios noticed 3. No unit test opens a screen. Four causes:

1. Adding a scenario costs the developer's approval, because all of `spec/` is locked. Leaving it out costs nothing. Six of eight merged pull requests that changed screens came without one.
2. The coverage check is satisfied when a test merely names a rule.
3. Screens are exercised only on the emulator, which takes about 18 minutes, so nobody wants more of it.
4. Nobody owns the scenario set. Agents live for one task.

## 2. The solution

One mechanism for each cause:

1. **Adding tests is free, weakening them is the developer's.** `spec/features` (what the product does) stays theirs. Agents add scenarios without asking. Removing one, or lowering a promise, goes to them.
2. **A test counts only when it was seen to fail.** Each rule is split into **cases**: short statements that can be checked. Each case names its test and a **planted break**: a one-line fault on which that test must fail.
3. **The same scenario files run in a browser in about a minute**, on every pull request. The emulator keeps running.
4. **A weekly test keeper**: a scheduled agent that breaks the app in new ways, counts what the tests notice, and adds the missing tests.

```mermaid
flowchart LR
  subgraph BEFORE["Before"]
    direction TB
    b1[Rule in the spec] --> b2[Code] --> b3[Scenario is optional<br/>and needs an approval] --> b4[Check: some test<br/>names the rule] --> b5[Screens tested only on<br/>the emulator, 18 min] --> b6[Nobody owns the tests]
  end
  subgraph AFTER["After"]
    direction TB
    a1[Rule in the spec] --> a2[Checkable statements] --> a3[Test and planted break,<br/>in the same pull request as the code] --> a4[Check: the test fails<br/>on the broken app] --> a5[Browser in a minute,<br/>then emulator and real build] --> a6[Weekly keeper breaks the app anew<br/>and closes the gaps]
  end
```

## 3. Spec-driven development

```
rule (the developer) -> cases -> test + planted break -> code -> test passes on the app and fails on the break
```

- The rule in `spec/features` directs the work. The agent that builds it derives the cases, one for each clause that can break separately. The reviewer checks that no clause is missing.
- The builder writes the test in the same pull request. A separate tester agent for each pull request was rejected: it doubles sessions and splits responsibility. Independence comes from the approved rule text, the planted break, the reviewer, and the weekly keeper.
- A bug found by a person becomes a case, with that bug as its planted break.
- The code is not generated from the spec. [Research](../research/spec-as-source-of-truth.md) found that approach unproven at product scale; a spec that is checked against the code is what works.

Example entry of the **proof map**, the file that replaces the present rule trace:

```yaml
HI-5:
  - case: A workout restored from the trash is back in the journal.
    level: flow
    check: flows/trash.yaml
    break: { file: src/ui/screens/Profile.tsx, find: "restoreWorkout(ctx, t.id)", replace: "deleteWorkoutForever(ctx, t.id)" }
```

## 4. Test levels

| Level | Owns | Does not test | Runs | In gym-tracker |
|---|---|---|---|---|
| Static | Types, module limits, a complete proof map | Behaviour | every PR | TypeScript, ESLint, proof check |
| Logic | Calculations, tables of cases, sync merging | Screens through imitations | every PR, 15 s | Vitest |
| Integration | Server with database, migrations, two simulated phones | What a user taps | every PR, same run | Vitest |
| **Flow** | Every rule a user can see or do, on real screens with real storage. The result is read back on another screen | Tables of edge cases, looks | every PR, about a minute | Scenario files in Chromium |
| Device | What a browser cannot show: app killed and reopened, back button, keyboard, notifications | Each rule again | every PR, 18 min | Maestro on the Android emulator |
| Release | The exact file people install: real sign-in, second phone, deleting the account; later, updating over an old version | Feature coverage | every PR and `main` | Release check |
| Pictures | Looks, for the developer | Behaviour | when screens change | `ui-shots` |

Screens get no separate component tests: those would run against imitations of the data layer and need a second set of tools. Instead, **no logic in screens**; it belongs where the logic level can reach it.

## 5. What is measured

- **Functional coverage** = Must rules whose every case is proven, out of all Must rules. Proven means the test exists at the stated level, passes on the app and, for flows, fails on its planted break. Naming a rule counts for nothing.
- **Code coverage** has a floor on logic folders only (rules, sync, storage, server: 90 to 96% today). The floor can rise, not fall. There is no single target for the whole code: it is easily met by tests that check nothing.
- **Mutation testing** (a tool breaks the logic automatically) runs weekly and only reports.

A planted break is run on a pull request only when its case or scenario was added or edited. All of them run every night. *This is the simplification of Fable's design, which also ran them whenever the app file changed: a refactor would then turn red only because the break no longer fits the new code. The nightly run finds those, and the keeper repairs them.*

<!-- spec: covers=.claude/skills/testing-a-change/**,.claude/skills/test-keeper/** -->
## 6. How agents are obliged

| Strength | What |
|---|---|
| **CI blocks the merge** | Flows fail in the browser. A Must rule has no proven case and is not on the known-gap list, which can only get shorter. A new or edited scenario does not fail on its planted break. A coverage floor falls. A screen changed, the proof map did not, and the description has no `No spec impact: <reason>` line. The description does not say whether it fixes a defect ([the ledger](../../factory/problems.md#the-ledger)) |
| **Goes to the developer** | A case or scenario is removed while its rule exists, a level or floor is lowered, a rule moves to "check by hand" |
| **Reviewer judges** | Every clause has a case; the break is narrow; the result is read back; the "no impact" reason is true; no logic in screens |
| **Weekly keeper** | New faults, unstable tests, all planted breaks |
| **Skills (instructions)** | `testing-a-change` for builders: which level, how to write a flow and a break, what is forbidden. `test-keeper`: the keeper's job description, which the weekly job loads directly |

False alarms: a flow is retried once and reported as unstable; a refactor that changes no behaviour costs one sentence; floors sit one point below the measured value.

## 7. Who owns the tests

- The **proof map** remembers what is promised, what proves it and what is missing.
- Each **builder** answers for the rules its pull request touches, and CI holds it to that.
- The **keeper** answers for the whole set. The daily digest shows when it last ran; more than eight days is reported as a problem.

## 8. Every product

The skills live in dim-forge and load for every agent of the project. The tools are built in gym-tracker without product names in them. dim-forge is public since 2026-12-23, so products call [the shared tools](../../factory/testing.md) directly, without copies. A web app uses the same flow level and has no device level. A service without screens uses request-and-answer scenarios as flows. A new product has the checks on from its first commit.

Two lines are in [practices.yaml](../../factory/memory/practices.yaml): P-13 (a test seen to fail for every Must rule) and P-14 (coverage of logic does not fall). The daily check shows them as missing in gym-tracker until steps 5 and 6 below are done.

## 9. Trade-offs

- A pull request that changes behaviour gets longer: a case, a scenario and a break. Fable estimates 10 to 20% more tokens; not measured.
- One more scheduled agent runs weekly on the developer's subscription, and one more file is maintained.
- Agents may edit scenarios that the developer has not seen. The planted breaks, the reviewer and the weekly faults guard against weakening.
- A browser is not a phone. The emulator run stays because of that.
- No money: GitHub's machines are free for a public repository. A private product pays for minutes.

**The strongest argument against:** builders write the breaks too, so they prove only what the builder thought of. A weekly independent run alone might give most of the benefit. Therefore the first steps below deliver exactly that, and the check of breaks on pull requests can be dropped if it adds nothing.

## 10. Alternatives

1. **Only the weekly keeper, and free adding of tests.** Plus: least machinery. Minus: gaps are found up to a week after the merge. Gives up: prevention.
2. **Classic approach: component tests and 80% code coverage.** Plus: familiar, one number. Minus: the number is easy to satisfy with empty tests and says nothing about the spec. Gives up: the link to the rules.
3. **Everything on the emulator, a scenario required by a written rule.** Plus: no new tool. Minus: each scenario makes an 18-minute check longer. Gives up: speed.

## 11. How we will know

Three numbers a week:

| Number | Today | Goal in a month |
|---|---|---|
| Small changes in the logic that the tests notice ([mutation score](../../factory/testing.md#mutation-score)) | 78% (971 of 1,242, 2026-12-24) | never below the product's floor; the floor goes up |
| Pull requests changing behaviour that bring a test | 2 of 8 | 90% |
| Defects found after merge that a scenario could have caught | not counted | at most one a week |

First keeper run, 2026-12-23, after the known gaps were closed: 8 of 15 new breaks noticed ([report](https://github.com/pogodin/gym-tracker/issues/114)); tests for the other seven were added. It took 21 minutes and $2.90 at list price, paid by the subscription. The keeper counted 24 of 24 behaviour changes of the last seven days with a test; it judges that itself, so treat it as an estimate.

If the first stays low while functional coverage looks high, the breaks are too easy and the design is failing.

## 12. Rollout

State on 2026-12-24: all steps are done (gym-tracker #107, #109, #110, #112, #117, dim-forge #71, #134, #139). The tools are here ([how products use them](../../factory/testing.md)) and gym-tracker calls them.

| # | Step | Where | The developer |
|---|---|---|---|
| 1 | This document, two skills, two practices | dim-forge | one approval on the dashboard: it changes the factory's rules |
| 2 | Browser run of the scenario files | gym-tracker | no |
| 3 | Unlock adding scenarios (`spec-guard`), send weakening to the developer, start the keeper | gym-tracker | one approval on the dashboard: it changes CI |
| 4 | Close the 32 gaps, worst first: kg stored as lb, trash, export and import, "Only this time" | gym-tracker | no |
| 5 | Proof map replaces the rule trace; floors for logic | gym-tracker | one approval after all: it changes the reviewer's prompt and the guards |
| 6 | First keeper run, numbers in the digest | both | no |
| 7 | Tools move to dim-forge, now that it is public | both | one approval in each repository: agents' instructions, and a workflow that uses keys |

Step 4 waits for step 3, because until then a new scenario needs an approval. Step 3 removes a contradiction: the accepted [registry](../../factory/autonomy.yaml) already lets agents add a scenario for an existing rule, while gym-tracker's `spec-guard` still demands a label that always leads to the developer.

Later, after four weeks of data, the emulator could run only what needs a phone on each pull request, and everything at night. That is a separate decision.

## 13. What still needs a person

| Item | Why a machine cannot | What covers part of it |
|---|---|---|
| Google's own sign-in window | It belongs to Google; automating it needs a real Google account on the virtual phone, which Google guards against robots | Email sign-in in the release check; a unit test for what our app does after Google answers. Look at it by hand only when sign-in code changes |
| Sound and vibration on a locked phone | An emulator has no speaker or motor to observe | The scheduled notification can be checked; the feeling cannot |
| Whether it feels right | Judgement | Screenshots on the decision card |

## 14. iPhone

| Step | Paid Apple account ($99 a year) |
|---|---|
| Build and run scenarios on an iPhone simulator | not needed |
| Install on one's own iPhone from a Mac, for 7 days | not needed |
| TestFlight, App Store, most real-phone clouds | needed |

Before the nightly run can start: let the scenarios find elements by visible or spoken label, because the HTML ids they use on Android were not found on iPhone (research note, section 6); regenerate the iPhone project (it still uses the retired CocoaPods), and replace the Android-only `back` step in the scenarios. Accounts on iPhone also need an iOS app registered in Firebase.

## 15. Running it safely

- **No secrets.** The release check creates a throwaway account with a random password on each run and deletes it at the end. A run that is cancelled midway can leave an empty account in the test project; that is harmless.
- **Shared test server.** The release check talks to the deployed test server on purpose. A pull request that changes the app and the server together must keep the server compatible with the old app, which installed apps need anyway.
- **Scenarios on the test build use a server started for the run** from the pull request's own code, so a server bug on `main` does not fail unrelated pull requests (gym-tracker#69).
- **Tool versions are pinned.** An update is a reviewed change.

## 16. Not verified

- How long the browser run takes on GitHub's machines. Here 12 scenarios took 20 seconds.
- Whether Maestro's own browser mode, still in beta, can play the files. If so it replaces our small player.
- The cost of the keeper and of mutation testing.
