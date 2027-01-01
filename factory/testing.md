<!-- spec: covers=factory/testing/**,.github/workflows/random-tests.yml,.github/workflows/mutation.yml,.github/workflows/test-keeper.yml,.github/workflows/proof.yml,.github/workflows/product-trial.yml -->
# Testing tools that products call

Why they exist: [testing across the development cycle](../docs/design/product-testing-framework.md), accepted by the developer on 2026-12-23. Products run these files from here instead of copying them, always in the version on `main`.

| Tool | What it does | How a product runs it |
|---|---|---|
| [proof.mjs](testing/proof.mjs) | Plants the breaks of the proof map in a copy of the app and checks that the named test notices each one | `npm run proof`; `--check` in `npm test` |
| [play.mjs](testing/play.mjs) | Plays Maestro scenario files in a browser | `scripts/flows/run.sh`, which also starts the app |
| [record.mjs](testing/record.mjs) | Records a [demo video](#demo-videos) from a scenario file with captions | `npm run demo` |
| [proof.yml](../.github/workflows/proof.yml) | New and edited breaks on a pull request, all of them at night | called from the product's workflow |
| [test-keeper.yml](../.github/workflows/test-keeper.yml) | The weekly [test keeper](../.claude/skills/test-keeper/SKILL.md): 15 new breaks, a report, a pull request with missing tests | called from the product's workflow |
| [random-tests.yml](../.github/workflows/random-tests.yml) | Every night, the product's random tests with new seeds | called from the product's workflow |
| [mutation.yml](../.github/workflows/mutation.yml) | Every week, the share of small changes in the logic that the tests notice | called from the product's workflow |

```mermaid
flowchart LR
  subgraph F["dim-forge"]
    T["proof.mjs, play.mjs,<br/>record.mjs"]
    W["proof.yml, test-keeper.yml,<br/>random-tests.yml, mutation.yml"]
    S["skill: test-keeper"]
  end
  subgraph P["product"]
    M["spec/proof, spec/scenarios"]
    N["npm run proof, test:e2e:flows,<br/>test:random, test:mutation"]
    C["short workflows:<br/>when to run"]
  end
  C --> W --> N --> T --> M
  S --> W
```

## What a product provides

- `scripts/factory.sh`: fetches dim-forge into `node_modules/.cache/dim-forge`, where the tools find the product's own `yaml` and `playwright`. Copy it from gym-tracker.
- npm scripts `proof`, `test`, `lint` and `test:e2e:flows`.
- `spec/features/*.md` with rules written as `**AB-1 (Must)**`, the proof map in `spec/proof/*.yaml`, scenarios in `spec/scenarios/flows/*.yaml`.
- `scripts/flows/run.sh [NAME...]`: builds the app, starts it on the ports in `FLOW_API_PORT` and `FLOW_APP_PORT`, and calls `play.mjs`. `scripts/flows/device-only.json` lists the flows that only a phone can play, each with a reason.
- Tests of rule tables (`spec/scenarios/rules/*.json`), if it has any, run by `src/domain/specRules.test.ts`.
- For random tests: `npm run test:random`, Vitest tests that take their seeds from `RANDOM_FROM` and `RANDOM_COUNT` and have the seed in their name.
- For the mutation score: `npm run test:mutation`, which writes `reports/mutation/mutation.json` (Stryker's `json` reporter), and a floor in the call.
- For the keeper: the secret `CLAUDE_CODE_OAUTH_TOKEN`, and `FACTORY_MERGE_TOKEN` as a secret or in the environment `factory`. The product's workflow names both under `secrets:`. Without the name a called workflow gets no key, not even one that is in the environment ([actions/runner#4453](https://github.com/actions/runner/issues/4453)). `FACTORY_AGENTS=off` stops it.

## The proof map

```yaml
HI-4:
  - case: "A deleted workout leaves the journal."
    level: flow
    check: spec/scenarios/flows/deleted-workout-restored-or-gone.yaml
    break:
      file: src/ui/screens/History.tsx
      find: "await run((ctx) => trashWorkout(ctx, w.id));"
      replace: "void trashWorkout;"
```

| Level | Proven by | Break |
|---|---|---|
| `unit` | a Vitest test: `check` is its file, `test` a part of its name. For a rule table, `check` is the JSON file and `test` the name of the case | yes |
| `flow` | a scenario, played in the browser | yes |
| `device`, `release` | a scenario on a virtual phone, or the check of the file people install | no: too slow for each break |
| `manual` | a person; `reason` says why a machine cannot | no |
| `gap` | nothing yet; `reason` says why | no |

`--check` fails when a Must rule has no case, a case names a test that does not exist, a flow proves nothing, a test names an unknown rule, or a flow uses a step the browser player does not know.

**On the screen too.** A calculation can be right while the screen shows something else: on 24 December 2026 the tests noticed 4 of the keeper's 15 breaks, and not one of the 4 was noticed by a flow. So each Must rule needs at least one case that is not a calculation: a flow, a test of the real component (`.test.tsx`), a phone, or a reason why no machine can look. A product turns this on with `--check --screens`. A rule that no screen can show goes into `spec/proof/not-on-screen.json` with the reason; in gym-tracker adding one is the developer's decision, like every weaker check.

### Adding or repairing a case

1. One case for each part of the rule that can break on its own. Write it as a statement about the app.
2. Choose a break that a real change could make and that leaves the rest of the app working. `find` must occur exactly once in the file. A break that stops the app from starting is refused. So is one that makes the code loop forever: a run is stopped after 5 minutes.
3. Run `npm run proof -- RULE`. `NOT PROVEN ... still passes` means that the test is too weak, or that the break changes nothing a user could notice. Find out which before changing either.

## Demo videos

Before a release the developer sees the new part as a video ([lifecycle, section 6](lifecycle.md#6-the-developer-sees-it-before-anyone-else)). `record.mjs` plays a scenario file slowly in a phone-sized browser, marks every tap and puts captions above the picture. A demo is written like any scenario, with one more step:

```yaml
- caption: "Add a set, enter weight and reps"
- tapOn: { id: "add-set-0" }
```

A demo that no longer fits the app fails and leaves a picture of the screen where it stopped, so a video cannot show something the app does not do. Captions in another language come from a file, `{"caption in the demo": "caption on the video"}`; a missing one is an error. That file stays out of the repository, which is in English. It needs `ffmpeg`. In gym-tracker: [docs/demos](https://github.com/pogodin/gym-tracker/tree/main/docs/demos).

## Random tests

A pull request always plays the same seeds, so it never fails by chance. The other side: a rare order of events stays hidden for ever. One data-loss bug of 24 December 2026 needed seed 111, and the tests stopped at 100. So each night plays up to a thousand seeds that belong to that day alone. A failure opens one issue labelled `random-tests` with the failing seeds; the same command replays them on any computer.

## Mutation score

A tool changes the logic in every small way it knows, one change at a time, and counts how many changes the tests notice. The changes are the same each week, so weeks can be compared, unlike the keeper's breaks, which are chosen anew. The report is one open issue labelled `mutation`: files with the most gaps come first. Below the floor it is also a `problem`. The floor only goes up; lowering it is a weakened check. Screens are left out: there the tool mostly changes styling.

The [test keeper](../.claude/skills/test-keeper/SKILL.md) stays, to find gaps on screens and in wiring. Its "N of 15" is a list of gaps, not a score: 15 chosen breaks are too few to compare two weeks.

## Rules of the browser player

- It knows a fixed list of steps. An unknown step or selector fails the flow; nothing is skipped silently.
- A failed flow is played once more. If it passes only then, it is reported as flaky.
- Android's back button is imitated: Escape when a sheet is open, otherwise one step back in the browser's history.
- `extendedWaitUntil` waits for 15 seconds at most.
- `launchApp` waits for the element whose id matches `FLOW_READY_ID`, set by the product's `run.sh`.
- Set `PW_CHROMIUM` to use a preinstalled Chromium. Pictures of failures go to `flow-failures/`.

## Safety of the keeper

The agent has no write access and no key except the subscription's. A [guard](testing/keeper/path-guard.sh), fetched after the agent has finished, rejects everything but added tests. A separate job that never runs the agent's code checks again and opens the pull request, which is reviewed like any other. The guard and the workflow are in the [trust core](../.github/ai-review/trust-core.txt): changing them needs the developer.

A change here reaches every product at once. The tools have [their own tests](testing/proof.test.mjs) in CI, and every change is tried on a product before the merge.

## Trying a change on a product

A pull request that changes `factory/testing/**` or a workflow starts [product-trial.yml](../.github/workflows/product-trial.yml). It takes gym-tracker as it is on `main`, gives it the pull request's version of the factory, and checks four things: the proof map is still valid, two planted breaks are still noticed, all browser scenarios still play, and the product's calls still name every key, input and permission that the workflows ask for.

- **It has no keys and can only read**, because the pull request's code runs in it. So it does not start the shared workflows themselves; it checks how they are called.
- **It never tries the reviewer.** The reviewer holds the keys and runs only from `main`; no pull request may choose another version of it. What is checked after such a merge: [drills.md](drills.md#after-a-change-to-the-reviewer).
- **A new key or input** cannot be named by the product before it exists here. Add it as optional, and add this line to the description: `Products must follow: <link to the product's pull request or issue>`. The mismatch is then a warning.
- By hand: `FACTORY_REF=<branch> npm run proof` in the product.
