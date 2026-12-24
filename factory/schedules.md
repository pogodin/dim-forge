<!-- spec: covers=factory/scripts/schedules.py,.github/workflows/schedules.yml -->
# Scheduled jobs that must not go missing

GitHub starts scheduled jobs up to 7.5 hours late and sometimes skips one, without an error. A nightly check that silently does not run looks the same as one that found nothing.

```mermaid
flowchart LR
  M["Every merge into main,<br/>and once a day"] --> W["schedules.yml<br/>in each repository"]
  W --> Q{"Did every workflow<br/>with a schedule start<br/>in time?"}
  Q -->|"no"| S["Starts it"]
  Q -->|"yes"| N["Nothing"]
  D["Daily digest"] --> R["Names what is late,<br/>was started again<br/>or is switched off"]
```

- **No list to maintain.** Every workflow file with a `cron:` line is watched.
- **When it counts as late:** a daily job after 36 hours, a weekly one after 8 days, a monthly one after 33 days. Jobs that run more often are judged like daily ones. A start by hand counts as a start. A new workflow is counted from the day it was added.
- **It starts a job at most once per period**, because its own start counts too. A workflow that was switched off is only reported, never started: somebody decided that.
- **After every merge**, because the watch's own schedule can be skipped like any other.
- **Each repository watches itself** with the job's own token, so no key is needed. A product adds a short workflow that calls [schedules.yml](../.github/workflows/schedules.yml) with `actions: write`, on `push` to `main` and once a day.
- A job that is started this way has the event `workflow_dispatch`. So a workflow reports a failure on every event except `pull_request`, not only on `schedule`.

Tests: `factory/scripts/test_schedules.py`.
