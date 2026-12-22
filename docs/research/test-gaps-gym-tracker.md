# Do gym-tracker's tests keep up with the app? (22 December 2026)

Measured on gym-tracker `fa05937` in a throwaway copy. All faults are listed at the end. An independent run by the Fable model repeated 7 of the 39 with the same results.

## Method and its limits
- 39 one-line faults were put into the app one at a time. After each: all 310 unit tests, and the real Maestro YAML files replayed in Chromium (not on the emulator): 11 acceptance flows and release flow 1 up to the sign-in step.
- `app-closed-while-typing` cannot be replayed this way (it needs a real app restart) and is excluded. The three assistant web flows (`ai-flows.cjs`), the before/after pictures and release flows 2 and 3 were not run against the faults.
- 4 faults are controls that the flows should notice. The other 35 were chosen by reading the screens, on purpose mostly where a gap was suspected. So this is NOT an unbiased sample: it proves what is missed, not a general percentage.
- The local server's cap on filed requests made one flow fail late in the run; those cases were repeated on a fresh server and passed.

## Result
- Controls: 4 of 4 noticed by scenarios.
- Probes: 3 of 35 noticed by scenarios (rest timer never starts, restore of a workout version, restore of a program version). 32 not noticed by anything that was run.
- Unit tests noticed 0 of 39: the faults are in the screens, and no unit test opens a screen. Two (C1, M2) would also have stopped at the compiler, only because the fault left an unused import.
- The worst of the unnoticed: a weight typed in kg is stored as lb; restoring a workout from the trash erases it; cancelling a workout deletes it for good; export writes an empty file; import adds nothing; "Only this time" changes the program.

## Code coverage by unit tests (statements)
Everything 54% (branches 44%). domain 96%, sync 96%, data repositories 91%, server 90%, ui/layout 87%, features 27%, ui/kit 11%, platform 2%, **screens 0%** (715 statements).

## Functional coverage by the spec
- 58 rules. The trace check calls 53 verified: it accepts any test that names the rule id, at any level.
- About half of the rules are named by no device scenario (32 of 58): AC-4, 5, 7, 8; AI-1, 3, 5, 6, 7, 10; HI-1; PR-2..5; TP-1, 5, 6, 7, 8; WR-2..8, 11, 14, 15, 20, 21. Some need none (AI-10, for example, is a server rule), others are user actions.
- A name is not proof: `ai-remove-rest-timer` says it covers reset and never presses it (fault M34 unnoticed); `template-delete-keeps-history` names HI-4 (delete a workout) and never deletes one (M14 unnoticed); `workout-from-template` cancels but never looks in the trash (M2 unnoticed).
- A first reading said the restore step of `edit-past-workout` proves nothing. The experiment disproved that: M20 was noticed.

## Why it happened
- Six merged PRs changed screens without a scenario: #79, #70, #48, #44, #40, #39. Two came with one: #81, #50.
- No rule asks for it. CLAUDE.md, the working-with-code skill and the reviewer prompt ask for unit tests or "a test", never for a scenario at a given level.
- `spec/` is a protected folder (label `gate:spec`, Sergey's approval), so for a builder adding a scenario costs an approval and leaving it out costs nothing.
- Nobody owns the scenario set.
- `scripts/e2e-web/spec-flows.cjs`, a hand-made browser copy of the flows, runs nowhere.

## Speed
- Unit tests about 15 s. Emulator job about 18 min for 11 flows (audit). The same YAML files replayed in Chromium: 12 flows in 20 s on this machine, with a 60-line throwaway player. It is not the product's phone build: no native plugins, no Android WebView.

## The faults

| Fault | Rule | Noticed by scenarios |
|---|---|---|
| Finish does not save the workout (control) | WR-19 | 6 flows |
| "Last time" column always empty (control) | WR-9 | previous-sets, workout-from-template |
| Duplicate program does nothing (control) | TP-1 | template-versions |
| Units switch does nothing (control) | AC-3 | units-switch |
| Empty workout button starts nothing | WR-7 | **no** |
| Cancel workout deletes instead of moving to the trash | WR-19, HI-5 | **no** |
| "Move down" does nothing | WR-6, WR-10 | **no** |
| "Remove set" does nothing | WR-10 | **no** |
| "Remove exercise" does nothing | WR-10 | **no** |
| Timed exercise saves seconds as reps | WR-11 | **no** |
| "Save as new template" behaves as "Only this time" | WR-12 | **no** |
| "Only this time" changes the template | WR-12 | **no** |
| "+15" on the rest timer does nothing | WR-14 | **no** |
| Typed rest time is ignored | WR-14 | **no** |
| Auto-finish notice never shown | WR-20 | **no** |
| Elapsed time stays at zero | WR-21 | **no** |
| Rest timer never starts | WR-13 | ai-remove-rest-timer, workout-from-template, release 1 |
| "Delete workout" does nothing | HI-4 | **no** |
| "Delete forever" does nothing | HI-5 | **no** |
| Restoring a workout from the trash erases it | HI-5 | **no** |
| Restoring a program from the trash erases it | HI-5 | **no** |
| Calendar marks no days | HI-1 | **no** |
| Changing the workout date does nothing | HI-2 | **no** |
| Restoring an earlier version of a workout does nothing | HI-3 | edit-past-workout |
| Reordering exercises in a program does nothing | TP-1 | **no** |
| Renaming a program is not saved | TP-1 | **no** |
| Exercise suggestions never appear | TP-5/TP-6 | **no** |
| "Rest / Go light" marks never appear | TP-7 | **no** |
| Restoring a program version does nothing | TP-3 | template-versions |
| Picking exercises for charts does nothing | PR-1 | **no** |
| Period buttons do nothing | PR-2 | **no** |
| Change over the period always shows 0 | PR-3 | **no** |
| Tapping an exercise name does nothing | PR-5 | **no** |
| Theme choice does nothing | AC-4 | **no** |
| Export writes an empty file | AC-5 | **no** |
| Import reads the file but adds nothing | AC-5 | **no** |
| Bar and plates are not saved | AC-8 | **no** |
| Reset layout does nothing | AI-8 | **no** |
| Weight typed in kg is saved as lb | AC-3 | **no** |
