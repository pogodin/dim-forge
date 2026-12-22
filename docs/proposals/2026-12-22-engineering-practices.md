# Proposals: engineering practices for every product

Date: 2026-12-22. Status: **decided, except for the items named below.**
Decisions so far, all on 2026-12-22:

- **Group 1:** the free lock on `main` for product repositories (1.2) accepted. Private dim-forge follows a written rule instead of a paid plan.
- **Group 2:** accepted: weekly updates, security fixes at once, pinned build tools, no secrets in code. Limiting the keys of each agent (second half of 2.4) was not put to him.
- **Group 3:** accepted, with the additions in [database versioning](2026-12-22-database-versioning.md) (3.9 to 3.16).
- **Group 4:** accepted as the checklist [before the first outside users](../../factory/before-first-users.md). 4.5 and 4.6 were not put to him.
- **Group 5:** accepted for development ([0007](../decisions/0007-factory-memory.md)).

Sources and evidence: [research note](../research/engineering-practices-with-ai.md). Reviewed by an independent model, which removed four items and added three.
How products are tested is proposed separately by the testing framework.

"Today" describes gym-tracker on 22 December 2026, the only product so far.

## 1. Nothing enters the product unchecked

Cost: about 5 minutes of settings per product by Sergey. No quick fix past the checks, even in a hurry. Protection of a private repository such as dim-forge needs a paid GitHub plan.

| # | Practice | Today |
|---|---|---|
| 1.1 | Every change passes style, type, test and build checks before it can merge | Runs on every pull request |
| 1.2 | The main branch is locked: changes get in only through checked pull requests | Not locked |
| 1.3 | A reviewer that is not the author approves each change, and is itself tested with planted defects | Works |
| 1.4 | The author of a change cannot weaken the checks that judge it | Partly: the spec and the main CI file are guarded, other workflows and tests are not |
| 1.5 | Every automated job has only the rights it needs | Four workflows do not state their rights |

## 2. Dependencies and secrets

Cost: a weekly pull request with updates, each using CI time and tokens.

| # | Practice | Today |
|---|---|---|
| 2.1 | Exact dependency versions are locked | Yes |
| 2.2 | Third-party CI components are pinned to an exact commit, and no installer runs straight from the internet | Two components unpinned, one such installer |
| 2.3 | A bot proposes updates once a week, security fixes at once | No |
| 2.4 | Secrets are blocked before they reach the repository, and each agent gets only the keys it needs | Not verified |

## 3. User data is not lost and the server trusts nobody

Cost: slower work on anything that stores data.

| # | Practice | Today |
|---|---|---|
| 3.1 | Data upgrades are tested on data from older versions, and a failed one leaves the old data intact | Yes |
| 3.2 | One user can never read another's data, proven by a test | Yes |
| 3.3 | The server enforces limits itself and does not trust the app | Assistant yes; sync limits in gym-tracker#47 |
| 3.4 | The app says "done" only after the server confirmed it | Assistant yes, by a past fix |
| 3.5 | Sign-out and account deletion cannot silently lose unsent data | Deletion yes; sign-out in gym-tracker#44 |
| 3.6 | Yesterday's app keeps working with today's server, because phones update late | Not checked |
| 3.7 | AI features: answers are validated, use is limited per user and in total | Yes |
| 3.8 | Text from users or the internet never reaches an agent that can change code | The one such loop is switched off until its guard is fixed |

## 4. Before the first outside user

Cost: possibly paid services, a second server environment, and Sergey's hands for keys. Prices are brought to him case by case. Nothing here is needed while only we use the product.

| # | Practice | Today |
|---|---|---|
| 4.1 | Builds are signed with a private key that has a backup | The key is public in the repository |
| 4.2 | Crashes and outages report themselves | No |
| 4.3 | Backups exist and a restore has been tried | No |
| 4.4 | Returning to the previous version is one rehearsed step | No |
| 4.5 | Test and production are separate | Set up in configuration, production never deployed |
| 4.6 | Privacy policy and store requirements are met | Not checked |

## 5. How the factory remembers

Cost: a few minutes of Sergey's time a week; some upkeep of the list.

| # | Practice | Today |
|---|---|---|
| 5.1 | A script compares every product with the accepted practices each day and lists what is missing. It reports, it does not block. Practices it cannot verify by itself are shown as "declared" | No (now being built) |
| 5.2 | Once a week Sergey gets a short list of lessons from products that may apply to others. Only the ones he accepts enter the factory | No |
| 5.3 | Limits between code modules, and links between documents and code, are enforced by tools | Yes, in gym-tracker |
| 5.4 | The factory's own agents have a spending limit and an off switch | Only for the app-request loop |

## First lessons waiting for a decision (5.2)

1. Tests ran a special build with sign-in switched off and so missed a real sign-in bug (gym-tracker#46). Belongs to the testing proposal.
2. The test database had none of the real one's limits (found in gym-tracker#47). Belongs to the testing proposal.
3. Random actions on two devices found four sync bugs that hand-written examples missed (gym-tracker#33). Belongs to the testing proposal.
4. An approval belongs to one commit, so a conflict in a generated file makes Sergey approve the same change twice.
5. Two agents fixed the same bug at once because neither saw what the other was changing.
6. Grey suggested values looked entered, but confirming saved nothing: what a field shows must be what is saved (gym-tracker#50).

## Considered and dropped

- A limit on the median size of pull requests: a number after the fact, easy to game.
- A lesson line in every pull request: too much filler. Lessons come from defects and setup trouble instead.
- Automatic staged rollout: gives no signal with a handful of users.
- Pinning GitHub's own CI components: little gain for the upkeep.
