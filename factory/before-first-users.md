# Before the first outside users

A product passes this list before anyone outside the project uses it. Accepted by Sergey on 2026-12-22 ([proposal](../docs/proposals/2026-12-22-engineering-practices.md), group 4). Nothing here is needed while only we use the product. A paid service is brought to him with its price first.

- [ ] **Own signature.** Builds are signed with a private key that is not in the repository and has a backup. Sergey creates and stores the key; agents never handle it.
- [ ] **Crash reports.** Crashes in the app and failures on the server report themselves, without users' data in them.
- [ ] **Backups.** Backups exist, and a restore has been tried once from start to finish. Record the date and how long it took.
- [ ] **Way back.** Returning the server to the previous version is one rehearsed step. It returns the code and leaves the database ([why](../docs/proposals/2026-12-22-database-versioning.md)). A phone app cannot be returned remotely, so the way out there is a fixed release.
- [ ] **App version.** The app tells the server its version, and the server can ask one that is too old to update.

Not decided yet: separate test and production environments, and the privacy policy with the store requirements. Bring both to Sergey before a launch.

How to record it: add the capability `outside_users` to the product's file in [`memory/products/`](memory/products/) and point P-10 at the product's own filled-in copy of this list.
