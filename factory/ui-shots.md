<!-- spec: covers=factory/ui-shots/**,.github/ai-review/get-shots.sh,.github/ai-review/captions.sh,.github/ai-review/refresh_shots.py,.github/workflows/ui-shots-refresh.yml,.github/workflows/ui-shots.yml,dashboard/server/shots.ts,dashboard/src/Shots.tsx,dashboard/src/shotText.ts,dashboard/ui-shots.screens.mjs -->
# Before/after screenshots of interface changes

The developer, 2026-12-22: when a change touches the interface, do not describe it in text. Show the screen before and the screen after, side by side, and say exactly what changed, because two close screenshots can look the same.

**The rule.** Every pull request that changes an interface, in any product and in the dashboard itself, shows the developer each changed screen as a before/after pair with one or two sentences under it. No agent has to remember this: the `ui-shots` workflow takes the pictures.

**No pictures, no review, no change** (the developer, 2026-12-22). An interface change is impossible until a person has looked at its before and after pictures and approved it. So every pull request with a changed screen goes to the developer, whatever the reviewer thinks of it. If the pictures can't be made, the change does not go forward: it is not reviewed, gets no decision card and does not merge.

## How it works

1. **Take.** On every pull request that touches files able to change a screen, `ui-shots.yml` builds the base and the pull request, opens the screens listed in the product's screens config in both, with the same demo data, a fixed clock where the app shows time, and repeatable random values.
2. **Compare.** `ui-shots.mjs` compares the two pictures of each screen pixel by pixel. Unchanged screens are dropped. A screen that differs is photographed again on both sides, and only a difference that is there both times counts. On changed ones it records the places that differ, at most four frames.
3. **Store.** The pictures and `manifest.json` go to the `ui-shots` branch of the same repository, under `pr-<number>/<commit>/`. A new push replaces the pictures of that pull request.
4. **Describe.** The AI reviewer waits for the `ui-shots` check (`.github/ai-review/get-shots.sh`, at most 25 minutes, usually a few), looks at each pair and writes `ui_changes` in its decision: per screen, what exactly is different in the two pictures (in English and Russian). A script checks that every changed screen has its words (`captions.sh`). If some are missing, the AI is asked once more, only for them; if they are still missing, there is no card.
5. **Show.** The decision card on the dashboard puts the pair right after the problem: "Было" and "Станет" side by side, also on a phone, changes framed, and "Что поменялось" underneath. A tap opens one picture large, with a switch between the two. The "Было / Станет" text is left out when there are pictures. More than three screens: the rest is folded.

## When main moves

The developer, 2026-12-22: when two pull requests change the interface and one is merged, both pictures of the other are out of date and must be taken again against what is in `main` now.

- **Somebody pushes** (for example after a conflict): both pictures are taken again, against the current `main`.
- **Nobody pushes**: after every merge `ui-shots-refresh.yml` looks up which screens it changed. Every open pull request with one of the same screens gets `main` merged in. That is a new commit, so the old card goes away, both pictures are taken again and the review starts over. A comment tells the author agent.
- Products call `ui-shots-refresh.yml` from dim-forge instead of keeping a copy, and name `FACTORY_MERGE_TOKEN` in the call: without the name it arrives empty.
- A pull request that conflicts is skipped. Its author merges `main` in, and that push takes the pictures.

Known limits: a pull request that merges within seconds of the other one is not caught, and neither is a change that shows on a screen only together with the other pull request.

## What fails the check

- A listed screen can't be opened in the new version: update the config in the same pull request.
- Interface files changed and no screen looks different. Either the changed screen or state is not in the config (add it), or nothing visible changed. Then say so in the description, `No visible change: <reason>`, and re-run the failed job (the description is read again).

A failed check stops the change: the reviewer does not start and comments why, the developer gets no card, nothing merges. The same happens when the check gives no result or the pictures can't be stored. If the check passes but the reviewer sees in the code a visible change that is on no picture, it sends the pull request back, however many rounds it takes.

After re-running the check, re-run the `review` job too. A push does both.

## Rules for author agents

- A new screen, dialog or state goes into the screens config in the same pull request.
- When you show the developer an interface change in chat, attach the pair, not a description. `<screen>-pair.png` in the output is both versions in one picture. Under it, name the exact element and how it differs ("the Finish button is green instead of blue"), never "improved the screen".
- Run it locally before you push:

  ```bash
  git worktree add --detach /tmp/base origin/main   # then npm ci in it
  node factory/ui-shots/ui-shots.mjs --config dashboard/ui-shots.screens.mjs --base /tmp/base --head . --out /tmp/shots
  ```

  `PW_CHROMIUM=/path/to/chromium` uses an installed browser; `--only name,name` takes fewer screens.

## Adding it to a product

1. Copy no tool. Add `.github/workflows/ui-shots.yml` with the same `pull_request` trigger and one job **named `ui-shots`** (`get-shots.sh` finds the checks by that name), permissions `contents: write` and `pull-requests: read`, and `uses: pogodin/dim-forge/.github/workflows/ui-shots.yml@main`. Its four inputs say where the app and the screens config are and which files count. Example: [gym-tracker](https://github.com/pogodin/gym-tracker/blob/main/.github/workflows/ui-shots.yml). The app needs `playwright` in its own `package.json`.
2. Write the screens config: `viewport`, `serve(dir, port)` (how to start the app), `screens` (`name`, `title`, `open(page, url)`; `open` may return an element to photograph only that part), and optionally `prepare(baseDir, headDir)`.
3. Add the product's interface files to `INTERFACE` in `dashboard/server/shots.ts`, so that the card can say when pictures are missing.
4. Test it on two copies of the same version: it must report 0 changed. Anything else is chance in the demo data.

## Limits

- The pictures come from the web build in Chromium at phone size, not from a real Android phone. What only the phone app shows (in gym-tracker: signing in and the account section) is not on them. A change there can't go forward until the screens config can show it.
- Pictures show the top of a screen as a person first sees it, not what is below the fold, and no movement.
- Pictures in a public repository are public. Only demo data goes into them.
