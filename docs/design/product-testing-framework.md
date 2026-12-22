# Product testing framework

Status: **proposed, waiting for Sergey's decision**. Nothing here is a factory rule until he accepts it; he decides which parts become one. The checks he asked for directly in [gym-tracker](https://github.com/pogodin/gym-tracker) are being built there meanwhile.
Research behind it: [product testing technologies](../research/product-testing-technologies.md).

## 1. What Sergey asked for

1. The product is tested without a person. He tests by hand only what no machine can test.
2. The checks run on every pull request. If something that worked is broken, the pull request cannot merge.
3. The factory should do this for each new product by itself. Which conclusions become factory rules is his decision.

## 2. What went wrong first

On 22 December Sergey installed the acceptance build, signed in with Google and saw "Signed in. Your data now syncs." next to a "Sign in" button that was still there. Nothing synced. The unit tests and the emulator scenarios were green. Why:

- **The tested app was not the shipped app.** The emulator scenarios run a test build where accounts are switched off, so no machine had ever opened real sign-in.
- **The app claimed success without checking it.** The banner appeared as soon as the sign-in call returned, and sync errors were swallowed.
- **A stand-in was kinder than the real thing.** Server tests used an imitation of the database without its limit of 50 queries per request.

An emulator then ran the same APK and caught the bug by itself (see the research note, section 6).

## 3. Proposed rules for every product

1. **Test what ships.** Before merge, the exact file (or deployment) users get is exercised on a virtual device or browser, with real sign-in and a real server.
2. **Check the outcome, not the message.** "Synced" is proven by reading the data on a second, empty device, not by a banner.
3. **Each bug is caught at the cheapest layer that can see it.** Many fast checks, few slow ones.
4. **A bug found by a person becomes a check** in the same pull request that fixes it. The check is shown to fail on the broken version.
5. **Imitations are honest.** Imitate only what cannot run in a check, give the imitation the real thing's known limits, and state what it leaves out.
6. **Builders cannot weaken the checks that judge them.** Scenarios live in the protected `spec/` folder.
7. **A red check means a broken product.** Outages are reported as outages. A retry that passes is reported as flaky, never hidden.
8. **What stays manual is a list with a reason for each line**, reviewed at every gate, and it should get shorter.

## 4. Before and after

```mermaid
flowchart LR
  subgraph BEFORE["Before"]
    direction TB
    B1[Pull request] --> B2[Unit tests]
    B1 --> B3[Test build,<br/>accounts switched off] --> B4[Virtual Android]
    B2 --> B5[Merge]
    B4 --> B5
    B5 --> B6[Real build] --> B7[Sergey's phone:<br/>first real check]
  end
  subgraph AFTER["After"]
    direction TB
    A1[Pull request] --> A2[Unit and integration tests]
    A1 --> A3[Scenarios in browser<br/>and on virtual Android]
    A1 --> A4[Real build] --> A5[Release check on virtual Android:<br/>real sign-in, second phone]
    A2 --> A6[Merge]
    A3 --> A6
    A5 --> A6
    A6 --> A7[Same check again,<br/>then published]
  end
```

## 5. The layers

| # | Layer | What it proves | Tool in gym-tracker | When | Blocks |
|---|---|---|---|---|---|
| 0 | Static | Types, import boundaries, every Must rule has a check | TypeScript, ESLint, spec-trace | every PR | merge |
| 1 | Rules | Business rules, tables of cases, random inputs | Vitest | every PR | merge |
| 2 | Integration | Database, migrations, sync, server within its real limits, native plugins behaving as they really do | Vitest, SQLite, Worker tests with a query budget | every PR | merge |
| 3 | Scenarios, test build | Whole journeys with recorded AI answers | Playwright in a browser, Maestro on an Android emulator | every PR | merge |
| 4 | **Release check** | The exact install file: log a workout, sign in, second phone, delete the account | Maestro on an Android emulator | every PR, and `main` before publishing | merge and publishing |
| 5 | iPhone | The same scenarios on an iPhone simulator | Maestro on a macOS machine | nightly, once section 7 is done | nothing yet |
| 6 | Real phone | Only what is on the manual list | a person | at gates | the gate |

Layer 3 and layer 4 answer different questions. Layer 3 covers many rules in repeatable conditions. Layer 4 covers one main journey in real conditions. A new product may start with layers 0, 1 and 4 and grow the others.

An AI agent that explores the app on a virtual phone and files what it finds is a useful later addition. It will never decide a merge, because the same app can get different verdicts.

## 6. What still needs a person

| Item | Why a machine cannot | What covers part of it |
|---|---|---|
| Google's own sign-in window | It belongs to Google; automating it needs a real Google account on the virtual phone, which Google guards against robots | Email sign-in in the release check; a unit test for what our app does after Google answers. Look at it by hand only when sign-in code changes |
| Sound and vibration on a locked phone | An emulator has no speaker or motor to observe | The scheduled notification can be checked; the feeling cannot |
| Whether it feels right | Judgement | Screenshots on the decision card |

## 7. iPhone

| Step | Paid Apple account ($99 a year) |
|---|---|
| Build and run scenarios on an iPhone simulator | not needed |
| Install on one's own iPhone from a Mac, for 7 days | not needed |
| TestFlight, App Store, most real-phone clouds | needed |

Before the nightly run can start: let the scenarios find elements by visible or spoken label, because the HTML ids they use on Android were not found on iPhone (research note, section 6); regenerate the iPhone project (it still uses the retired CocoaPods), and replace the Android-only `back` step in the scenarios. Accounts on iPhone also need an iOS app registered in Firebase.

## 8. Running it safely

- **No secrets.** The release check creates a throwaway account with a random password on each run and deletes it at the end. A run that is cancelled midway can leave an empty account in the test project; that is harmless.
- **Shared test server.** The release check talks to the deployed test server on purpose. A pull request that changes the app and the server together must keep the server compatible with the old app, which installed apps need anyway.
- **Scenarios on the test build should use a server started for the run**, so a server bug on `main` stops failing unrelated pull requests. Not done yet.
- **Tool versions are pinned.** An update is a reviewed change.

## 9. Cost

Money: none. GitHub's standard machines, macOS included, are free for public repositories. A private product pays for minutes. Time: the release check adds about 6 minutes, in parallel with the other checks. A paid device cloud is worth considering only before a wide release.

## 10. Rollout

| # | Step | Where |
|---|---|---|
| 1 | Release check on every pull request | gym-tracker |
| 2 | Scenarios on the test build use their own server; retried flows are reported | gym-tracker |
| 3 | iPhone project regenerated, nightly simulator run | gym-tracker |
| 4 | Update test: install over the previous version, data stays | gym-tracker |
| 5 | Only if accepted: the runner and workflow become a reusable part of the factory kit, and the engineering standard checks that each product has them | dim-forge |
