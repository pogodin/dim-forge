# Review and plan, 22 December 2026

Where the factory and its pilot app stand after the first three days, and what comes next. Based on an independent review by a separate model, with its main findings checked against code and logs before they were written here.

**Status: proposed.** The two-week freeze in section 3 needs Sergey's decision. Everything else follows from decisions already made.

## 1. Where we are

| | Works, with evidence | Not proven yet |
|---|---|---|
| **App** | All first-version features merged. Two-device sync test passes on 100 random runs. The server went live on 22 December (`/health` answers). The Android build publishes itself. | A real workout logged by a person. Sync against the live database. A second phone. The production server (never deployed). Restoring lost data. Crash reports and a "report a problem" entry do not exist yet. |
| **Factory** | AI review and merging without the owner. Fire drills: 5 of 5 planted defects caught. The drift audit found 16 differences and led to fixes in code. | Scheduled AI jobs: the only scheduled digest so far fell back to plain counts, and the weekly review and audit share the cause. Two of three drills with real pull requests did not run. Starting a second product. |

The first real test on a phone found in minutes what the checks had missed: signing in with Google did not start sync (gym-tracker#46). That is the strongest argument for the order below.

## 2. What the review found

| Problem | State |
|---|---|
| Sync used up to 3 database queries per row; the free plan allows 50 per request, so a normal workout was likely to fail | Fixed in gym-tracker#47 |
| A row could stay hidden from a second device; history from the old app was never uploaded | Fixed in gym-tracker#47 |
| Free anonymous logins could use up the AI balance, flood the public issue list and fill storage | Fixed in gym-tracker#47 |
| Importing a file over existing data lost newer sets | Fix ready, follows #47 |
| Scheduled AI jobs refuse to start because a bot, not a person, starts them | Fix ready, needs the owner (`.github/`) |
| The dashboard showed the state of 21 December | Fixed in #48 |
| The only build is signed with a debug key that is public in the repository, so anyone could sign an "update" to it | Before the beta, step 4 |
| `main` is not protected in either repository, so the review rules hold only by agreement | Step 5 |
| The AI build loop runs its guard script from the tree it is checking, with the merge token in reach | The loop stays off until fixed |

## 3. Balance

Most of the owner's approvals so far were about the factory changing itself, while nobody had logged a workout. Proposal: **no new factory features for two weeks.** Fixes to what exists continue. The testing framework the owner asked for on 22 December is product work and continues.

- Paused: new dashboard features, new kinds of drills, the AI build loop, more kinds of spec checks.
- Kept: AI review, the drift audit, the existing drills, the digest.

## 4. Next week

| # | Step | Who | Done when |
|---|---|---|---|
| 1 | Merge #44, #46, #47 and the import fix; publish a new build | Agents | The new build is on the phone and a workout reaches the server |
| 2 | Accept the app, then log three real workouts on three days | Sergey | Three workouts in the journal, the same three on the server |
| 3 | Record the audit's missing rules in the spec | Agents, Sergey approves | dim-forge#35 closed |
| 4 | Release signing and the production server | Agents prepare, Sergey adds the keys | A signed build signs in against production; test logins are refused there |
| 5 | Protect `main` | Sergey, 5 minutes | A direct push to `main` is rejected |
| 6 | Beta kit: "report a problem", crash reports, usage counters, privacy note, one rehearsed restore | Agents, Sergey approves the texts | Each works on a real phone |

Sergey must sign with a private key **before** the first outsider installs: changing the key later forces everyone to uninstall, which deletes data that was never synced.

## 5. Next month

| Step | Done when |
|---|---|
| Private beta through Google Play internal testing | Five people outside the project have logged at least two workouts each |
| Features picked from what testers ask the assistant for, next to our own UI work | Every shipped feature names its request or decision |
| Product kit: one template with the workflows, prompts, labels, rules and one setup checklist | A "hello world" second product gets its first self-merged change and a live server in under 2 hours, with under 30 minutes of the owner's time |
| Cost per change, from the review logs | The Claude plan is chosen from numbers |

The product kit is the factory's real exam: it exists to make several startups in 2027 cheap to start, and today it has served one product.
