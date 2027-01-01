# Playbook: crash reports, copies and the way back

How a product learns that something broke, keeps its users' data and returns to a working state. First built for gym-tracker on 2026-12-25 ([pull request](https://github.com/pogodin/gym-tracker/pull/139)); on approving it the developer asked to carry the approach to other startups and to look for other approaches worth adding. The rules that came out of it are P-15 to P-18 in [practices.yaml](../../factory/memory/practices.yaml); what to do at which stage is in [before-first-users.md](../../factory/before-first-users.md).

## The approach

```mermaid
flowchart LR
  APP["App on the phone"] -->|"crashes, without<br/>what people typed"| CR["Crash service"]
  DEP["Deploy"] --> OK{"Does the server<br/>answer?"}
  OK -->|"no"| PREV["Previous version,<br/>by itself"]
  OK -->|"yes"| SRV["Server and database"]
  SRV -->|"every night"| COPY["Copy, 30 days"]
  COPY -->|"every week"| TRY["Restored into an<br/>empty database<br/>and counted"]
  SRV -.->|"by hand, rehearsed"| BACK["Earlier version,<br/>earlier moment<br/>or a copy"]
```

| Part | What makes it trustworthy | In gym-tracker |
|---|---|---|
| Crash reports | CI breaks the real app on an emulator and waits until the crash service accepts the report | `src/platform/crashes.ts`, `scripts/release-check/crash-report.sh` |
| Copies | Each copy is read back when it is made; every week the newest is restored and its rows are counted | `worker/ops/backup.mjs`, `backup.yml` |
| Way back for code | A deploy that does not answer returns by itself. The database is left alone, which works because its changes only add ([why](../proposals/2026-12-22-database-versioning.md)) | `worker.yml`, `worker/ops/release.mjs` |
| Way back for data | By hand and only with the developer's yes, because newer data is lost | `server-rescue.yml` |
| Rehearsal | One button plays a bad release, damaged data and a lost table on a throwaway server | `worker/ops/rehearse.mjs` |

Result at the real host on 2026-12-25, the day it was merged: the [rehearsal](https://github.com/pogodin/gym-tracker/actions/runs/51775463092) came back from all three disasters in 77 seconds, and the [first copy](https://github.com/pogodin/gym-tracker/actions/runs/51775465455) (183 rows) was restored in full. Both passed at the first attempt, because the same scripts had run on a local database before.

## Pitfalls

1. **A public repository has public build artifacts.** Never put a copy of users' data there.
2. **Going back in time breaks sync.** A phone remembers what it has already sent and does not send it again, so everything since the restored moment is missing on the server. The server must say that it was restored, and devices must then send everything again. Test it with two devices.
3. **A crash report quotes what people typed.** An error text can hold a name or a piece of an imported file. Cut quoted parts out on the phone, before sending.
4. **"Sent" has to be checked at the right address.** Other parts of the same SDK send to the same vendor, and their success looks the same in the log.
5. **`adb shell am crash <package>` can hit the WebView's helper process.** Give it the process id of the app.
6. **Copies outlive a deleted account.** Say for how long, in the product's documents and later in its privacy policy.
7. **Keys open only on `main`,** so a rescue cannot be tried at the real host before its merge. Test the logic with a local database on every pull request, and run the rehearsal right after the merge.

## Other approaches we looked at

| Approach | What it adds | Verdict |
|---|---|---|
| Staged release in Google Play: an update goes to a part of the users and can be [halted](https://support.google.com/googleplay/android-developer/answer/6346149?hl=en) | A bad update reaches few people. Those who have it keep it | **Add**, before an open launch. Free. Only for updates, not for the first release |
| Off switches: a risky feature can be turned off from the server | The only quick remedy inside an installed app, which cannot be returned remotely | **Add**, before an open launch, for features that cost money or depend on somebody else (AI, payments). A flag from our own server is enough; [Remote Config](https://firebase.google.com/docs/remote-config) is ready-made and can compare crashes with and without a feature |
| A copy outside the main vendor account, the last part of the [3-2-1 rule](https://beancount.io/blog/2026/09/24/3-2-1-backup-rule-small-business-ransomware-restore-tests-guide) | Survives a lost, locked or broken-into account | **Add**, before an open launch or the first payment. Encrypted. The developer opens the second account |
| A check from outside that the server answers | We learn of an outage before users write | **Add**, before an open launch. From an outside service: GitHub starts scheduled jobs [hours late](../../factory/schedules.md) |
| Gradual server release: [a share of requests](https://developers.cloudflare.com/workers/versions-and-deployments/gradual-deployments/) goes to the new version | A bad version hurts few people | **Later**, with real traffic. With 20 users a 5% share tells nothing, and somebody has to compare the two versions |
| Updating the app's JavaScript without the store | A fix in minutes, and a way back inside the app | **Later.** Google's rules [allow it for a WebView](https://capgo.app/blog/android-live-updates-allowed-stacks/) with conditions (a vendor's reading; check the policy itself first). One more service that can change the app on every phone |
| Sentry instead of Crashlytics | Better reports of JavaScript errors | **No for now.** One more vendor; decision [0003](../decisions/0003-hosting-platform-proposed.md) chose Firebase |
| A second live copy of the whole server | Works through an outage of the host | **No.** The apps work offline; the price is out of proportion |

## Order for the next product

1. Crash reports with the first build that leaves our hands, together with the check that they arrive.
2. Copies and the automatic return with the first server that keeps users' data.
3. Merge, then run the rehearsal and one copy by hand on the same day. Write the date and the time it took into the product's rescue document.
4. The part "before an open launch" of [before-first-users.md](../../factory/before-first-users.md).

The scripts in gym-tracker are written for Cloudflare Workers and D1. Until a second product needs them they stay there; then they move into dim-forge and are called from it, like [testing](../../factory/testing.md).
