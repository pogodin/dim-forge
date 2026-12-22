# Review and plan, 22 December 2026

Where the factory and its pilot app stand after the first three days, and what comes next. Based on an independent review by a separate model, with its main findings checked against code and logs before they were written here.

**Status: current plan, factory first.** On 22 December Sergey set the order of priorities: the goal is a factory that creates applications. The gym app is the example it learns on, not a goal of its own. Two parts still need his decision and are marked *(decision)*.

## 1. Where we are

| | Works, with evidence | Not proven yet |
|---|---|---|
| **App** | All first-version features merged. Two-device sync test passes on 100 random runs. The server went live on 22 December (`/health` answers). The Android build publishes itself. | A real workout logged by a person. Sync against the live database. A second phone. The production server (never deployed). Restoring lost data. Crash reports and a "report a problem" entry do not exist yet. |
| **Factory** | AI review and merging without the owner. Fire drills: 5 of 5 planted defects caught. The drift audit found 16 differences and led to fixes in code. | Scheduled AI jobs: the only scheduled digest so far fell back to plain counts, and the weekly review and audit share the cause. The gym-tracker drill with real pull requests passed end to end; the two in dim-forge did not run (a token without access to commit statuses, fix in #50). Starting a second product. |

The first real test on a phone found in minutes what the checks had missed: signing in with Google did not start sync (gym-tracker#46). That is why every escaped defect now becomes an automatic check (section 5, step 4).

## 2. What the review found

| Problem | State |
|---|---|
| Sync used up to 3 database queries per row; the free plan allows 50 per request, so a normal workout was likely to fail | Fixed in gym-tracker#47 |
| A row could stay hidden from a second device; history from the old app was never uploaded | Fixed in gym-tracker#47 |
| Free anonymous logins could use up the AI balance, flood the public issue list and fill storage | Fixed in gym-tracker#47 |
| Importing a file over existing data lost newer sets | Fix ready, follows #47 |
| Scheduled AI jobs refuse to start because a bot, not a person, starts them | Fix ready, needs the owner (`.github/`) |
| The dashboard showed the state of 21 December | Fixed in #48 |
| The only build is signed with a debug key that is public in the repository, so anyone could sign an "update" to it | Before any outside tester installs it (section 7) |
| `main` is not protected in either repository, so the review rules hold only by agreement | Steps 5 and 10 |
| The AI build loop runs its guard script from the tree it is checking, with the merge token in reach | The loop stays off until fixed |

## 3. What "the factory works" means

An exam with six questions. Most have no number today, so measuring them comes first.

| # | Question | Today | Target in 30 days |
|---|---|---|---|
| 1 | How long from an empty repository to the first self-merged change and a live server? | Not measured. One product, set up by hand | Under 2 hours, under 30 minutes of the owner's time |
| 2 | How many issues became a merged change with no session and no human step? | 0. The build loop has never run | 10 in a row on the allowed kinds of change |
| 3 | How much of the owner's time does one shipped change take? | Not measured | Measured weekly; cards about the factory changing itself cut by half |
| 4 | How many defects does a person find after the merge? | Not measured; at least one (sign-in, gym-tracker#46) | Counted. Each one becomes an automatic check within 48 hours |
| 5 | Do the checkers still check? | Drills 5 of 5. Real-PR drills: 1 of 3 ran and passed, fix for the other two in #50. The scheduled digest writer failed | Drills 5 of 5 including real PRs; seven scheduled days in a row |
| 6 | What does a merged change cost? | Not measured | Known for each kind of change |

## 4. Biggest gaps

1. **Building is not automated.** Review and merging run alone, but almost every change is still written in a session someone started. The only unattended loop (`ai-build` in gym-tracker) is off and knows one kind of change.
2. **That loop's guard can be changed by the code it checks** (section 2).
3. **The factory is copied by hand, not installed.** The review workflow and its merge script are kept identical in both repositories by a comment; spec sync exists twice, in Python and in JavaScript; repository names are written into the dashboard, the scheduled jobs and the drill cases.
4. **The rules hold only by agreement.** `main` is unprotected, and agents act under the owner's own account.
5. **The autonomy ladder cannot move.** "Agent decides, owner can veto" is switched off until its timer exists, and nothing counts clean decisions.

## 5. Next 7 days

| # | Step | Exam | Who | Done when |
|---|---|---|---|---|
| 1 | Scheduled jobs start again; the build loop's guard comes from `main`, not from the patch | 5, 2 | Agents, Sergey approves | The digest writes itself on schedule; a patch that edits the guard is rejected |
| 2 | Collect the exam numbers from pull requests, labels and runs; show them on the dashboard | 3, 4, 6 | Agents | Questions 2 to 6 show real numbers since 20 December |
| 3 | First unattended builds: three small requests go through the loop | 2 | Agents, Sergey approves the look | Three issues become pull requests with no session |
| 4 | Every escaped defect becomes a check, starting with #46 | 4 | Agents, with the testing framework | The same bug, planted again, is caught |
| 4a | Mutation testing: find rules whose tests would not notice a break | 4, 5 | Agents | A list of such rules, each with a stronger test |
| 4b | The reviewer keeps looking after its first blocker. In both drill runs it named the quiet defect only after the loud one was gone | 5 | Agents, Sergey approves | Both defects are named in round one |
| 5 | Protect `main` in gym-tracker | 5 | Sergey, 5 minutes | A direct push is rejected |
| 6 | Factory kit, part 1: shared workflows and one spec sync, installed instead of copied | 1 | Agents, Sergey approves | The review setup in gym-tracker is a short file that points to the kit |

A public repository cannot call workflows that live in a private one, so the shared part of the kit needs its own small public repository. It holds no secrets, no plans and no owner data.

## 6. Rest of the month

| # | Step | Exam | Done when |
|---|---|---|---|
| 7 | Second product, from about day 10, built only through the factory *(decision)* | 1 | Question 1 has its first real number |
| 8 | The build loop also takes bug fixes, tests and refactoring | 2 | 10 unattended merges in a row |
| 9 | Veto timer and a counter of clean decisions. First, `factory/autonomy.yaml` goes on the reviewer's always-escalate list, so no agent can promote its own kind of decision | 3 | A wording change merges after 24 hours without a click |
| 10 | Agents get their own GitHub identity, then dim-forge `main` is protected (needs a paid GitHub plan or another solution) | 5 | Agents no longer act as the owner |
| 11 | Daily robot user; sampled audit of merged changes | 4, 5 | Both report in the digest |

**What the second product should be.** Small and unlike the gym app, so the kit cannot hide assumptions: a web service with a server, a database and one scheduled job, finishable in two or three days. Best of all, one of Sergey's own ideas for 2027 in miniature.

## 7. What the gym app is for

- **Stays**, because it exercises the factory: the current fixes, small requests and bugs as fuel for the build loop, one acceptance session per build on a real phone, one release signing and production deploy written down as a kit playbook.
- **Waits** *(decision)*: the beta with outside testers and the work only it needs (store listing, privacy note, usage counters). It returns when real users would teach the factory something.
- If the beta does go ahead, the app must first be signed with a private key: changing the key later forces everyone to uninstall, which deletes data that was never synced.
