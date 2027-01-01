# How we develop applications: the standard

For every product of the factory, from the first idea to the last update. Decision: [0009](../docs/decisions/0009-application-lifecycle.md). Where each rule comes from, and what was missing before: [research](../docs/research/application-lifecycle.md).

This page says **what happens and in which order**. The details of each part have their own page and are linked, not repeated. Names of stages and gates: [pipeline.yaml](pipeline.yaml).

The default shape of a product here is **a mobile app backed by our own server**. The app works from its own data on the phone; the server keeps devices in step and holds the keys.

**What the developer is asked, and when**

| Moment | Question |
|---|---|
| A new product | The brief: one page |
| A new or changed requirement | Is this what you want? Pictures when a screen changes |
| A requirement breaks the architecture | Which way to go, with before and after pictures |
| A release with something new, at most once a week | Watch, try, then one card: release it? |
| A release with repairs only | One card, nothing to try |
| Real data must be restored, money, keys, store terms | Always theirs |

<!-- map: lifecycle -->
```mermaid
flowchart LR
  IN["Something comes in<br/>idea, complaint, crash,<br/>new requirement"] --> SORT{"What is it?<br/>section 2"}
  SORT -->|"new or changed<br/>requirement"| SPEC["Requirement<br/>rule + examples"]
  SORT -->|"defect"| FIX["Failing test first"]
  SPEC --> ARCH{"Does the architecture<br/>still hold?"}
  ARCH -->|"yes"| BUILD["Build in<br/>small pull requests"]
  ARCH -->|"no"| ADR["Decision record"] --> BUILD
  FIX --> BUILD
  BUILD --> DEV["dev<br/>every merge, by itself"]
  DEV --> TRY["The developer tries it<br/>video, then their phone"]
  TRY -->|"remarks"| IN
  TRY --> REL{"Release?<br/>section 7"}
  REL -->|"the developer: yes"| PROD["prod<br/>version + tag + notes"]
  PROD --> WATCH["Watch"] --> IN
```

## 1. Starting a product

Before any code, one page: the [product brief](templates/product-brief.md). It asks who it is for, the one number that shows success, **the assumption that would sink the product if wrong and the cheapest way to test it**, what we will not build, the qualities with numbers (users, speed, cost, offline, privacy, platforms), and what is likely to change. The developer answers; the interviewer asks only what it cannot find out.

Then, before the first build: the package name on a domain we own, checked in the store; the `dev` environment (section 5); the practices in [memory/practices.yaml](memory/practices.yaml).

## 2. Whatever comes in gets one of five names

A running product gets wishes, complaints and surprises mixed together. The first question is always what the thing is, because the path differs.

| What it is | How to tell | What happens | Usual version |
|---|---|---|---|
| **Defect** `problem:product-bug` | The app breaks a rule that is written down | A test that fails because of it, then the fix ([problems.md](problems.md)) | patch |
| **Misunderstanding** `problem:spec-gap` | The app does what the rule says, but the rule is unclear, silent or not what was meant | The rule first, then the code. If the meaning changes, the developer decides | patch or minor |
| **New requirement** `idea` | Something the app never promised | Idea, the developer's choice, rule, code ([ideas.md](ideas.md)) | minor |
| **Changed requirement** `idea` | A promise we made is now wrong | As a new one, plus: what happens to people and data that rely on the old promise? | minor, or major if people must adapt |
| **Technical difficulty** `kaizen` if the factory causes it | Users see nothing, but each change gets slower or riskier | An issue with what it costs us. Small ones go along with the work that meets them; a large one is a decision record | none by itself |

Where things come from: the developer, people who use the app (a "Report a problem" entry in the app, the store, mail), crash reports, nightly tests, the audit, the [scout](scout.md). All of it ends as an issue. What users write is private: it stays in the product's own database, and the public issue is retold without their words.

### How bad is a problem

Severity is about the harm, not about who noticed it. The agent that picks the problem up sets it.

| Label | Harm | What we do |
|---|---|---|
| `severity:1` | Data lost or exposed, money lost, or the app cannot be used | Everything else stops, the developer is told in the chat at once. The server's code goes back to the last good version without waiting for them; restoring data is their decision. An app on phones cannot be taken back: the server refuses the broken version and asks for an update. The patch is ready and handed to the store the same day |
| `severity:2` | A main function is broken and there is no way around it | Next thing to be worked on. Patch release when it is ready |
| `severity:3` | Something is wrong, but there is a way around it | Fixed before new features of the same area. Goes with the next release |
| `severity:4` | Cosmetic | Fixed in passing, or closed honestly as "will not fix" |

A release never goes out with an open `severity:1` or `severity:2` that it would bring to more people.

## 3. Requirements and architecture

1. **A requirement is a numbered rule with examples** in the product's `spec/`, not a paragraph in a chat. The qualities of the brief (speed, cost, offline, privacy) are requirements too: each gets a number and, where a machine can measure it, a check in CI.
2. **Start as one simple system** with strict limits between its modules. Split a part off only when a measured need demands it.
3. **Architecture follows requirements, and says which.** Each decision record about architecture has a line **`Holds while:`** naming the assumptions it stands on, with numbers ("one person edits a workout at a time", "under 10,000 monthly users").
4. **Every new or changed requirement is compared with those lines**, before anything is built. All still true: build. One is broken: a new decision record with before and after pictures, and the developer decides. Old records are superseded, never rewritten.
5. **Choices that are cheap to undo are made quickly** and by agents. Choices that are not (where data lives, sign-in, the package name, a paid service) are made late, with alternatives, by the developer.

## 4. Building

- One `main` branch that could be released at any moment. Small pull requests, each with its test, reviewed by an agent that did not write it ([review policy](review-policy.md), [testing](../docs/design/product-testing-framework.md)).
- A feature that takes several pull requests, or that the developer has not accepted yet, merges **behind a switch: on in `dev`, off in `prod`**. The switch lives on the server, so it also works as an off switch for an app that is already on phones; when the server cannot be asked, the feature is off. The developer's yes to the release turns it on. CI plays the scenarios once more with the switches as `prod` has them. The switch is removed one release later.
- Old and new versions of an app live at the same time. Server and database changes go in two steps: add now, remove when no supported app version uses it any more (section 8; [rules](../.claude/skills/working-with-code/SKILL.md)).

## 5. Environments

| | On every pull request | `dev` | `prod` |
|---|---|---|---|
| For | Machines | The developer and the agents | People |
| Gets a change | Before the merge | After every merge, by itself | Only by a release |
| Server and database | Thrown away after the run. Only the release check signs in to `dev`, with accounts it deletes | Own, `<product>-dev` | Own, `<product>-prod` |
| Firebase project | None or `dev` | Own, `<product>-dev` | Own, `<product>-prod` |
| Keys | None of `prod` | Own | Own, opened only by the release workflow |
| Data | Made up | Made up; may be wiped | Real. Never copied to `dev` |
| App on the phone | Emulator | **"Name Dev"**, package `<package>.dev`, marked icon, version ends in `-dev` | "Name", from the store |

1. **Nothing is shared** between `dev` and `prod`: no database, no Firebase project, no key of a paid service, no signing key. One accepted exception: both servers run in one Cloudflare account, so they share its free limits. A product that comes near them gets the paid plan or an account of its own, which is a decision about money. Both are described by the same files and deployed by the same workflow, so they differ only in names and values.
2. **The names are `dev` and `prod`, everywhere**: projects, servers, databases, settings files. A Firebase project id can never be changed, so it is right from the start. Firebase adds random characters when a name is taken; that is fine, `dev` or `prod` stays in it.
3. **Both apps sit on one phone side by side.** That needs different package names, and different names and icons so that nobody enters real data into the wrong one. On Android one line of the build does it (`applicationIdSuffix ".dev"`), from the same code; this is Google's own recommendation ([research](../docs/research/dev-app-on-a-phone.md)).
4. A new free Google account can hold only about 5 to 10 Firebase projects, and every product takes two. Ask Google for more before the third product.

### Where the data lives

Data lives in up to three places, and each environment has its own copy of all of them.

| | What it is | Automatic tests | `dev` app | Store app |
|---|---|---|---|---|
| On the phone | A database file inside the app (SQLite). Android keeps it apart for each package name | New and empty each time | Its own | Its own |
| On the server | What the phones sync to | A throwaway one on the test machine | `<product>-dev` | `<product>-prod` |
| Sign-in, crash reports | Firebase. It holds accounts, not the product's data | Switched off or made-up users | `<product>-dev` | `<product>-prod` |

The `dev` app talks to a real server in the cloud, not to a laptop: the developer's phone must reach it from anywhere, and sync and sign-in can only be tried for real that way. Local copies are for automatic tests.

**No `staging` yet.** It is a third full copy, useful when a change cannot be proven in `dev`. Until then two things do its job: the store's test track carries the exact file that people will get, and a risky database change is tried on a restored copy of `prod` first, inside the same account. Add `staging` to a product when **one** of these becomes true:

- people pay for it, or an hour of outage costs real money;
- it depends on an outside system that behaves differently in its own test mode (payments, banks, partners);
- a problem reached `prod` that `dev` could not have shown, for the second time.

## 6. The developer sees it before anyone else

**Nothing goes to a store, not even to its closed test, before the developer has seen it work and had it in their hands.** This is the "acceptance on device" gate ([gates.md](gates.md)). It is not a search for defects, machines do that; it answers "is this what I wanted?".

1. **Video.** An agent plays the new part, in a browser of phone size or in an emulator when the phone itself matters, and records it: one to three minutes, captions say what is tapped and why. The steps come from the scenario files that the tests use, so the video shows the app as it is.
2. **Install.** One permanent link opens the newest `dev` build on the phone. Android asks once to allow installs from the browser; no developer mode and no cable. Later builds install over it and keep the data.
3. **Try.** A list of 5 to 10 steps, the same as in the video, each with what should happen. Then a few minutes without a list.
4. **Say.** By voice or text in the chat, in any order: liked, disliked, strange. The agent sorts it by the table in section 2, answers with the list of what it understood and what will happen to each point, and files the issues.
5. **Decide.** One card: "release it" or "after these points". It covers both gates, acceptance and release.

How much of it: a MAJOR or the first version gets all of it; a MINOR gets a video and the steps for what is new; a PATCH needs no trying, and the `dev` build is there if they want to look.

| How a build reaches a phone | For whom | Talks to |
|---|---|---|
| The link to the `dev` build | The developer and the agents. Nobody else: its data may be wiped and its signing key is public | `dev` |
| The store's internal test | The developer alone, before each first use of a track and after any change of keys or sign-in: install from the store, **sign in**, save something, see it on the server | `prod` |
| The store's closed test | Invited outside people, after the [checklist](before-first-users.md) | `prod` |
| The store | Everyone | `prod` |

The second row is there because the store signs the app with another key and it uses another Firebase project: sign-in can work in `dev` and fail only there. Firebase App Distribution (invitations by mail, feedback inside the app) is worth adding when a group tests `dev` builds.

From January 2027, over several months, Google extends to all countries the rule that apps installed outside the store come from a registered developer. The `.dev` package is registered in the product's Play Console account, and before that it gets a private signing key instead of the public debug key. On an iPhone there is no such link: test builds go through Apple's TestFlight and need the paid account.

## 7. Releases and versions

### When

- **A regular release once a week**, if `main` holds anything people would notice. What is not ready waits for the next one; nobody hurries a feature into a release.
- **A patch at once** for `severity:1` and `severity:2`. It is made from `main`, where unfinished work is switched off anyway. Only if `main` cannot go out: the released tag plus the fix, which has gone through `main` first.
- **The server alone** may be released at any time when no app update is needed. It is also a release: version, tag, `prod` by the same path.

### Which number

`MAJOR.MINOR.PATCH`, seen by people as the version of the app. The biggest change in the release decides; the numbers to the right go back to zero.

| Number | When | Example | Who decides |
|---|---|---|---|
| **PATCH** 1.4.2 → 1.4.**3** | Only repairs. Nothing new to discover | The timer no longer stops when the screen is locked | The rule |
| **MINOR** 1.4.3 → 1.**5**.0 | People can do or see something new, and everything they knew still works | Progress charts | The rule |
| **MAJOR** 1.5.0 → **2**.0.0 | People must adapt: a familiar way of working changes or goes, old data or old phones are no longer supported, or the product becomes something else | Workouts are planned by the week instead of by templates | the developer |
| **0.x** | Before the product is open to everyone. New things raise MINOR, repairs raise PATCH | 0.4.0 in the closed test | The rule |
| **1.0.0** | The day it opens to everyone | | the developer |

The store also needs an internal build number. It only ever grows, is computed from the version (1.5.0 is 1005000), and means nothing to people. The `dev` app shows the last released version and the run that built it, for example `0.4.0-dev.212`.

### How

1. **Ready?** All checks are green, the code has been running in `dev`, no open `severity:1` or `severity:2`, a risky migration was tried on a copy, and for something new the developer has tried it (section 6).
2. **Release pull request.** It adds one entry to `CHANGELOG.md`, the version and the notes, and nothing else ([how it is built](release.md)). The notes are in the words of the people who use the app. Their approval is the card of section 6.
3. **Its merge is the release.** That commit gets the tag `v1.5.0`, and everything below is built from the tag, never from a newer `main`. So the tag answers "what exactly do people have?".
4. **Server to `prod` first**, with the restore point and the automatic way back. Then the signed app.
5. **The store**: a test track, then a part of the users, then all. The very first version cannot go to a part.
6. **Watch for a day**: crashes, failures on the server, reports. Worse than before: stop the rollout. People who already have it keep it, so the way out is a patch.

### The first version in Google Play takes weeks

A new personal account may open an app to everyone only after **a closed test with at least 12 people for 14 days in a row**; the internal test does not count. Before that come the account's own checks, the questionnaires and the review by Google. So: open the account and start looking for testers when the product starts, not when it is finished. Uploading to the store and starting the rollout is done by hand in the console until agents get access to it, which is the developer's decision.

## 8. After the release

- Crash reports, nightly copies of the data and a rehearsed way back exist before the first outside user ([checklist](before-first-users.md)).
- **Old versions**: the server keeps working with every app version released in the last 6 months. An older one is asked to update; that happens by this rule, without a card. Cutting support earlier, or dropping a phone or a function, is the developer's decision, a MAJOR version, and is announced in the app before it happens.
- **Did it help?** Two weeks after a feature, look at the number it was supposed to move. No effect: improve it or remove it.
- **Retiring a product**: people are told, can take their data with them, and then the data, the keys and both environments are deleted. The developer decides.

## 9. What of this exists

Kept honest by the daily check of every product against [practices.yaml](memory/practices.yaml); what a product lacks is listed in its issue.

| Part | In the factory | In gym-tracker |
|---|---|---|
| Rules with examples, tests, review, small pull requests | yes | yes |
| Separate servers, databases and Firebase projects | P-19 | partly. Both servers use one AI key; the upload key can be opened by `dev` deploys; the settings file `.env.production` belongs to `dev` |
| `dev` app next to the store app | P-20 | yes, since 1 January 2027 |
| Version by the rule, tag, notes, one commit through all steps | P-21, [release.md](release.md) | being added; not used for a real release yet |
| Video, steps and a build on their phone before a release | this page; the [recorder](testing.md#demo-videos) | first video made on 31 December 2026 |
| Refusing app versions that are too old or broken | [checklist](before-first-users.md) | not yet |
| Severity | labels, this page | with the next problem |
| "Report a problem" in the app | this page | not yet: a product feature, the developer decides |
| `Holds while:` in decision records | this page | with the next record |
| Switches for unfinished features | this page | with the first feature that needs one |
