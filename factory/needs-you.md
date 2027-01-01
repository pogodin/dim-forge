<!-- spec: covers=dashboard/server/needs.ts,dashboard/functions/api/needs.ts,dashboard/src/NeedsYou.tsx -->
# Asking the developer for something ("Где нужно ваше участие")

The dashboard section **Где нужно ваше участие** lists every open issue (and PR) labelled `status:needs-sergey` in the factory repos and in the private dim-forge-notes (`dashboard/server/notes.ts`; left out while the token cannot read it). Each item opens **on the dashboard itself**: the full issue text, links, screenshots and the buttons. The developer should be able to act without opening GitHub or any thread. `factory/status.json` → `needsYou` is only a fallback shown when the live list can't load.

## The bar: self-contained, under a minute to understand

The developer said (2026-12-21): short issues with no links and no screenshots are unusable. Every request must answer, on its own:
1. **What exactly to do**, as numbered steps, each with a direct link (the exact settings page, the download, the file). Never "see the build thread".
2. **Why**, in one sentence.
3. **What it looks like**: screenshots for anything visual (UI to review, a settings screen to click). Put images inline.
4. **What "done" means** and what to do if something is wrong.

**Write everything on GitHub in English** (the developer's standing rule, 2026-12-21: the repos are public and others may join or fork). Plain words, no jargon. The dashboard shows Russian: its own UI, and the folded Russian copy of the request (below).

## Format

Open an issue in the repo the work belongs to, labelled `status:needs-sergey`:

```
Title: what the developer must do, verb first ("Review the app interface and approve it")

When: Dec 22              # optional: from when / by when; default "Когда сможете"
Now: yes                  # optional: it blocks work right now
Time: 10 min              # optional: how long it takes them
Done: I approve the interface   # optional: text of the main button; default «Сделано»

One or two sentences: what and why. This is the summary shown when collapsed.

### 1. First step or part
Steps with direct links. Screenshots inline:
![Caption shown under the image](https://github.com/pogodin/dim-forge/blob/main/review/<product>/<date>/<file>.png)
```

The meta lines must be at the very top. Images from `pogodin/dim-forge` or `pogodin/gym-tracker` (blob or raw URLs) are served through the dashboard. Put review screenshots in dim-forge `review/<product>/<YYYY-MM-DD>/` (merge them before linking to `main`). Phone screenshots: 390×844 viewport, two or three side by side read well.

## A choice between several things

Add `Pick: one` to the meta lines and write every option as a numbered section, `### 1. Title`. The dashboard puts a button under each option, plus «Ничего из этого». A `###` heading without a number ends the options. There is no main button, so leave `Done:` out. Never offer a button for only the first option.

## Russian copy for the dashboard

The developer, 2026-12-22: the cards should be in Russian, it is easier for them. Put the same request in Russian in a folded block at the end of the issue. The dashboard shows that block instead of the English text; without it, it shows the English.

```
<details><summary>Dashboard text (ru)</summary>

Title: Выберите, что улучшить
Time: 3 мин
Pick: one

Вступление, затем те же разделы с теми же номерами.
</details>
```

The options must have the same numbers in both languages: their pick is recorded on GitHub by number, with the English title.

## Must-read items

An issue that also has the `must-read` label is information the developer must read and understand, with check questions (`Q:` blocks). It is tagged «Важно, прочитать», listed first, and its main button unlocks after right answers. Format and rules: [attention.md](attention.md).

## Buttons and what the agent must do

| The developer presses | What happens | Agent's job |
|---|---|---|
| Main button (`Done:` text or «Сделано») | Comment "the developer marked this done", issue closed | Treat it as their approval of what the issue asked; continue |
| «Выбрать N» or «Ничего из этого» (`Pick: one`) | Comment "the developer picked N: title" or "picked none", issue closed | Read the comment, start what they picked, leave the rest |
| «Ответить / нужны правки» (Reply) + text | Their text posted as a comment, label `status:sergey-replied` added, issue stays open | Read the comment, do the work or answer, update the issue body (new screenshots, new steps), then **remove** `status:sergey-replied`. The item shows "ваш ответ у агента" until then |

Watch your open `status:needs-sergey` issues: re-check them whenever you report progress, close the ones already done, and never leave a reply unanswered.

PRs with the label are shown without buttons; a PR that also has `needs-decision` appears only under **Нужно ваше решение**.
