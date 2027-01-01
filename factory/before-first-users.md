# Before the first outside users

A product passes this list before anyone outside the project uses it. Accepted by the developer on 2026-12-22 ([proposal](../docs/proposals/2026-12-22-engineering-practices.md), group 4). Nothing here is needed while only we use the product. A paid service is brought to them with its price first.

- [ ] **`prod` of its own.** People get their own server, database, Firebase project and keys, apart from `dev` ([the standard](lifecycle.md#5-environments)).
- [ ] **Own signature.** Builds are signed with a private key that is not in the repository and has a backup. The developer creates and stores the key; agents never handle it.
- [ ] **Crash reports.** Crashes in the app and failures on the server report themselves, without users' data in them.
- [ ] **Backups.** Backups exist, and a restore has been tried once from start to finish. Record the date and how long it took.
- [ ] **Way back.** Returning the server to the previous version is one rehearsed step. It returns the code and leaves the database ([why](../docs/proposals/2026-12-22-database-versioning.md)). A phone app cannot be returned remotely, so the way out there is a fixed release.
- [ ] **App version.** The app tells the server its version, and the server can ask one that is too old to update.

How to build the middle three, with pitfalls: [playbook](../docs/playbooks/when-things-break.md).

## Before an open launch

The step from a few invited testers to anyone who finds the product in a store.

- [ ] **Staged release.** An update goes to a part of the users first and is halted when crashes grow.
- [ ] **Off switches.** Features that cost money or depend on another company can be turned off from the server.
- [ ] **A copy elsewhere.** An encrypted copy of the data lives outside the main vendor account.
- [ ] **A check from outside.** A service that is not ours notices that the server does not answer and tells us.

Not decided yet: the privacy policy with the store requirements. Bring it to the developer before a launch.

How to record it: add the capability `outside_users` to the product's file in [`memory/products/`](memory/products/) and point P-10 at the product's own filled-in copy of this list.
