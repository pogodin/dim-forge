# Database versions that move with the code

Status: **accepted by Sergey on 2026-12-22.** It extends group 3 (user data) of the [engineering practices](2026-12-22-engineering-practices.md), which he accepted the same day and found too thin on migrations and backward compatibility. The "today" column describes gym-tracker before the fix.

## The question

The code changes and the database must change with it. If the code goes back, what happens to the database, and to the data people wrote in between?

## What the industry does

1. **Every database change is a numbered file stored with the code.** The database keeps a list of the files already applied, so a release brings it to the right version by itself. Liquibase, Flyway, Cloudflare D1 migrations and Android Room all work this way. ([Fowler and Sadalage](https://www.martinfowler.com/articles/evodb.html), [D1](https://developers.cloudflare.com/d1/reference/migrations/), [Room](https://developer.android.com/training/data-storage/room/migrating-db-versions))
2. **Undo scripts exist, but they do not bring data back.** Liquibase: after a drop "the original data will not be restored" ([docs](https://docs.liquibase.com/workflows/liquibase-community/liquibase-auto-rollback.html)). Flyway: undo is "no substitute for having a robust backup/restore strategy", and for live databases rolling forward is generally preferable ([docs](https://documentation.red-gate.com/fd/implementing-a-roll-back-strategy-138347142.html)). Fowler and Sadalage did not find automated reverse migrations cost effective.
3. **So the safe way back is made in advance: expand, then contract.** First add the new structure next to the old one. Then move the code and the data. Remove the old structure in a later release. In between, the old and the new code both work on the same database, so the code can go back while the database stays. ([Parallel Change](https://www.martinfowler.com/bliki/ParallelChange.html), [PlanetScale](https://planetscale.com/blog/backward-compatible-databases-changes))
4. **A phone cannot be rolled back remotely.** Halting a Google Play release stops new installs and updates; the help page does not say that phones which already have it go back ([Google](https://support.google.com/googleplay/android-developer/answer/16285429?hl=en)). The way out is a new, fixed release.
5. **When devices sync, old and new app versions share one set of data.** Firefox requires every sync engine to keep fields it does not understand and send them back ([Mozilla](https://firefox-source-docs.mozilla.org/services/sync/payload-evolution.html)). Chrome built the same protection because old versions were erasing data written by new ones ([Chromium](https://www.chromium.org/developers/design-documents/sync/old-sync-clients-data-override-protection)).

## What happens on a rollback after new data was written

| Way back | Data written since the release | When |
|---|---|---|
| Return only the code; the database stays on the new version | Kept. The old code does not show the new fields | Default. Works only if the change was "add", not "replace" |
| Fix forward: a new release repairs the problem | Kept | On phones, and when old code cannot run |
| Undo script | Whatever was in the removed column or table is lost | Test databases, or before the change reached users |
| Restore a backup | Everything written after the backup is lost, for all users | Last resort, when the data itself is damaged. Sergey decides |

## Proposal

| # | Practice | gym-tracker today |
|---|---|---|
| 3.9 | Every database change is a numbered file in the same pull request as its code, applied automatically. Once merged, a file is never edited; CI checks this. Tests build the database from all the files | Files and automatic apply: yes, server and phone. The CI check: no. Server tests load only the first file by name, so a second one would go untested |
| 3.10 | Expand, then contract, for everything that old and new code share: the server database **and the data that phones and server exchange**. Add first, remove or change the meaning of a field in a later release. New fields are optional or have a default | Not written down |
| 3.11 | A rollback returns the code and leaves the database. We do not write undo scripts | Not written down, never rehearsed |
| 3.12 | A restore point is recorded before every server migration, and a restore is rehearsed once before the first outside user | D1 keeps 7 days of history on the free plan and 30 on the paid one. Nothing records the point, nobody has rehearsed it |
| 3.13 | Phone: upgrades are tested from the database of every store release, each step is applied whole or not at all, and an app that finds a newer database stops with a clear message instead of writing to it | Whole steps: yes. Upgrade test: from version 1 only. The newer database: no, the app opens it and carries on |
| 3.14 | Sync between versions: an old app never erases a field it does not know, skips kinds of records it does not know, and receives both after it is updated. CI proves it by syncing a phone on the previous database version with one on the latest | **No** (below) |
| 3.15 | The app tells the server its version, and the server can ask a version that is too old to update | No |
| 3.16 | Deleting users' data or a field that stores it is a separate change, made once no supported version uses it, and Sergey approves it | Not written down |

Tool: the rules are the same for any tool. gym-tracker already has numbered migrations for D1 (Cloudflare's own tool) and for the phone (a small runner in the app), so adding Liquibase would replace what works without closing the gaps above. For a product on PostgreSQL or MySQL, Liquibase or Flyway is the natural choice.

An independent review by a second model shaped 3.10, 3.14 and 3.15: on the server each record is stored as one JSON text, so the shape that old and new code really share is the synced data, not the server tables.

Cost: replacing or removing a stored field takes at least two releases instead of one. No paid service.

## The gap found in gym-tracker

Checked on 2026-12-22 with a throwaway test on `main`. A newer app adds a field to an exercise and syncs. An older app on the same account edits that exercise and syncs. The server's copy no longer has the field. The phone that wrote the field still has it, but a new or reinstalled phone would not receive it. It does no harm today, because no released versions differ in fields. It will on the first release that adds one, so 3.14 should be fixed before outside users.

Two more cases follow from reading `src/sync/engine.ts`; they were not run. A new kind of record would make an old app's sync fail every time, because it has no table for it. And an app that skipped a new field moves on, so it would not receive that field after it is updated.

Also checked with a test: an app that finds a database newer than it knows applies nothing and continues without an error.

## Not verified

- Whether Google Play offers any way to move phones back to an older version; the page read does not mention one.
- Cloudflare documents that a failed migration is rolled back and earlier ones stay applied ([wrangler d1](https://developers.cloudflare.com/d1/cli-commands/)). We have not tried it on our dev database.
