# Usage log

Purpose: measure how far the **Pro ($20)** plan carries the factory, so Sergey can decide between Max ($100) and Ultra ($200) with real numbers. Decision on 2026-12-20: stay on Pro for now and measure.

How to fill it: Claude records each step with its UTC start and end time and size. Sergey adds the usage he sees in claude.ai (Settings → Usage: % of the 5-hour window and of the weekly limit) at the end of a step or when he checks. Times are UTC.

| # | Date | Step | Start–end (UTC) | Size of the work | 5-hour window % (Sergey) | Weekly % (Sergey) | Notes |
|---|---|---|---|---|---|---|---|
| 1 | 2026-12-20 | Day 0.1: repo bootstrap, docs migrated, README, this log | 04:07–04:09 | 11 docs copied, links rewritten, 2 new files | | | Starting point: 27% of window used in earlier ~30 min chat |
| 2 | 2026-12-20 | Day 0.2: pipeline definition, gates, labels (synced to both repos) | 04:09–04:10 | 5 files, 10 labels × 2 repos | | | |
| 3 | 2026-12-20 | Day 0.3: dashboard v0 (Gate Inbox) with 12 unit tests, CI workflow, gate rule fix (approve = merge) | 04:10–04:12 | ~450 lines of code, 1 workflow | | | |
| 4 | 2026-12-20 | Day 0.4: gym-tracker CI, lockfile fix, lint fixes, business rules extracted + 10 unit tests, protected spec/, docs moved (gym-tracker PR #1) | 04:12–04:17 | 4 commits, ~300 lines | | | |

Total Day 0 agent time: about 10 minutes of wall-clock work in one session.
