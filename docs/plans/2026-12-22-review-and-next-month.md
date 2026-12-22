# Review and plan, 22 December 2026

Where the factory and its pilot app stand after the first three days, and what comes next. Based on an independent review by a separate model, with its main findings checked against code and logs before they were written here.

**Status: current plan.** Two answers from Sergey on 22 December set its direction:

- **The factory comes first.** The gym app is the example it learns on. Work on both continues.
- **The factory helps; Sergey decides.** It is not meant to run by itself or to create a product from nothing on its own. Everything with a large impact goes through him: the product, its features, how it looks and feels, money, and the overall direction. The factory's job is to bring him good ideas, including ones found by studying competitors, and to do as much of the work as possible once he has chosen. A next product comes later, when the factory is more developed, and he works on it together with the factory.

## 1. Where we are

| | Works, with evidence | Not proven yet |
|---|---|---|
| **App** | All first-version features merged. Two-device sync test passes on 100 random runs. The server went live on 22 December (`/health` answers). The Android build publishes itself. | A real workout logged by a person. Sync against the live database. A second phone. The production server (never deployed). Restoring lost data. Crash reports and a "report a problem" entry do not exist yet. |
| **Factory** | AI review and merging without the owner. Fire drills: 5 of 5 planted defects caught. The drift audit found 16 differences and led to fixes in code. | Scheduled AI jobs: the only scheduled digest so far fell back to plain counts, and the weekly review and audit share the cause. The gym-tracker drill with real pull requests passed end to end; the two in dim-forge did not run (a token without access to commit statuses, fix in #50). |

The first real test on a phone found in minutes what the checks had missed: signing in with Google did not start sync (gym-tracker#46). That is why every escaped defect now becomes an automatic check (section 5, step 4).

## 2. What the review found

| Problem | State |
|---|---|
| Sync used up to 3 database queries per row; the free plan allows 50 per request, so a normal workout was likely to fail | Fix in review, gym-tracker#47 |
| A row could stay hidden from a second device; history from the old app was never uploaded | Fix in review, gym-tracker#47 |
| Free anonymous logins could use up the AI balance, flood the public issue list and fill storage | Fix in review, gym-tracker#47 |
| Importing a file over existing data lost newer sets | Fix ready, follows #47 |
| Scheduled AI jobs refuse to start because a bot, not a person, starts them | Fix ready, needs the owner (`.github/`) |
| The dashboard showed the state of 21 December | Fixed in #48 |
| The only build is signed with a debug key that is public in the repository, so anyone could sign an "update" to it | Before any outside tester installs it (section 7) |
| `main` is not protected in either repository, so the review rules hold only by agreement | Steps 5 and 10 |
| The AI build loop runs its guard script from the tree it is checking, with the merge token in reach | The loop stays off until fixed |

## 3. What "the factory works" means

Six questions. They measure how well the factory helps Sergey, not how much it does without him. Most have no number today, so measuring them comes first.

| # | Question | Today | Target in 30 days |
|---|---|---|---|
| 1 | Does it bring good ideas? How many proposals reach Sergey with a source and an expected impact, and how many does he accept? | No regular proposals. The product scout is being built | A short list every week; the share he accepts is counted |
| 2 | How long from his "yes" to a result he can try? | Not measured | Measured for every accepted request, and getting shorter |
| 3 | Does he decide the right things, and how much time does it take? | Not measured | Every merged change to features, look, money or architecture traces back to his decision. His time per change is known |
| 4 | How many defects does a person find after the merge? | Not measured; at least one (sign-in, gym-tracker#46) | Counted. Each one becomes an automatic check within 48 hours |
| 5 | Do the checkers still check? | Drills 5 of 5. Real-PR drills: 1 of 3 ran and passed, fix for the other two in #50. The scheduled digest writer failed | Drills 5 of 5 including real PRs; seven scheduled days in a row |
| 6 | What does a merged change cost? | Not measured | Known for each kind of change |

## 4. Biggest gaps

1. **Ideas do not arrive by themselves.** Direction so far came from Sergey or from reviews he asked for. Nothing regularly looks at competitors and brings him proposals.
2. **After his "yes", work still waits for a session.** Review and merging run by themselves, but almost every change is written in a session someone started. The build loop (`ai-build` in gym-tracker) is off, knows one kind of change, and its guard can be changed by the code it checks (section 2).
3. **The factory is copied by hand, not installed.** The review workflow and its merge script are kept identical in both repositories by a comment; spec sync exists twice, in Python and in JavaScript; repository names are written into the dashboard, the scheduled jobs and the drill cases.
4. **The rules hold only by agreement.** `main` is unprotected, and agents act under the owner's own account.
5. **Nothing checks that big decisions really went through him.** The rules say so (`factory/autonomy.md`), but no audit samples merged changes against them.

## 5. Next 7 days

| # | Step | Question | Who | Done when |
|---|---|---|---|---|
| 1 | Scheduled jobs start again; the build loop's guard comes from `main`, not from the patch | 5, 2 | Agents, Sergey approves | The digest writes itself on schedule; a patch that edits the guard is rejected |
| 2 | Collect these numbers from pull requests, labels and runs; show them on the dashboard | 3, 4, 6 | Agents | Questions 2 to 6 show real numbers since 20 December |
| 3 | Product scout: studies competitors, app reviews and forums, and brings proposals with an expected impact | 1 | Agents, Sergey chooses | The first proposals are in front of him; nothing is built before he picks |
| 3a | Try the build loop on three small requests that Sergey has already approved | 2 | Agents, Sergey approves the look | Three approved requests become pull requests he can look at |
| 4 | Every escaped defect becomes a check, starting with #46 | 4 | Agents, with the testing framework | The same bug, planted again, is caught |
| 4a | Mutation testing: find rules whose tests would not notice a break | 4, 5 | Agents | A list of such rules, each with a stronger test |
| 4b | The reviewer keeps looking after its first blocker. In both drill runs it named the quiet defect only after the loud one was gone | 5 | Agents, Sergey approves | Both defects are named in round one |
| 5 | Protect `main` in gym-tracker | 5 | Sergey, 5 minutes | A direct push is rejected |
| 6 | Factory kit, part 1: shared workflows and one spec sync, installed instead of copied | 5 | Agents, Sergey approves | The review setup in gym-tracker is a short file that points to the kit |

A public repository cannot call workflows that live in a private one, so the shared part of the kit needs its own small public repository. It holds no secrets, no plans and no owner data.

## 6. Rest of the month

| # | Step | Question | Done when |
|---|---|---|---|
| 7 | Weekly direction talk: the best proposals, what each would change, and a recommendation. Sergey picks | 1, 3 | He has chosen from the list at least twice |
| 8 | The build loop also takes bug fixes, tests and refactoring. New features enter it only after his "yes" | 2 | Time from "yes" to a result he can try goes down |
| 9 | `factory/autonomy.yaml` goes on the reviewer's always-escalate list, so no agent can give itself more freedom. The veto timer stays off: nothing that waits for him goes ahead because he was silent | 3 | A change to the registry always reaches him |
| 10 | Agents get their own GitHub identity, then dim-forge `main` is protected (needs a paid GitHub plan or another solution) | 5 | Agents no longer act as the owner |
| 11 | Daily robot user; sampled audit of merged changes, including whether big ones had his decision | 3, 4, 5 | Both report in the digest |

Not planned this month: a second product. The shared kit is still worth building, because two repositories already keep copies of the same rules, and it will be there when he starts the next product.

## 7. What the gym app is for

- **It is where the factory is tried out:** the current fixes, his requests and bugs, one acceptance session per build on a real phone, one release signing and production deploy written down as a playbook.
- **The beta with outside testers stays a parallel track,** as Sergey decided on 21 December. It holds nothing else up.
- Before the first outside tester installs it, the app must be signed with a private key: changing the key later forces everyone to uninstall, which deletes data that was never synced. Store release and its cost are his decisions.
