# Research: how applications are developed, and what our factory lacked

Date: 2026-12-31. Asked for by Sergey: look again at how the industry develops applications (requirements, defects, changing requirements, architecture, environments, versions) and write it down as our standard. Result: [factory/lifecycle.md](../../factory/lifecycle.md).

"Today" describes dim-forge and gym-tracker on 31 December 2026, read from the code.

## Summary

- The **middle** of the cycle is at or above common practice: numbered rules, tests proven on a broken app, independent review, small pull requests, backups and a rehearsed way back.
- The **edges** were missing or informal: what to ask before building, how bad a defect is, when architecture must be reconsidered, what a version number means, when to release, and a `dev` app apart from the real one.
- Why: the factory began with "how do agents write code safely". The charter of 19 December had a staging and a production stage; the pipeline made from it kept "acceptance on device" and "store release" and no environments. The checklist for outside users listed the split of test and production as "not decided". Nobody compared the whole with an ordinary lifecycle until now.

## Area by area

### Requirements

| Common practice | Today | Gap |
|---|---|---|
| Start from an outcome, talk to target users every week, test the riskiest assumption first ([Product Talk](https://www.producttalk.org/discovery-in-startups.md)) | Interviewer, idea bank, monthly scout, weekly bets | No step that tests an assumption before building |
| Requirements are kept as a lasting specification and each change is written as a difference to it. Thoughtworks moved a tool that works this way to "Trial" in November 2026 ([OpenSpec](https://www.thoughtworks.com/radar/tools/openspec)) | `spec/` with numbered rules; changes are pull requests to it | None: the same idea without another tool |
| Qualities such as speed and cost are architecture-relevant requirements ([AWS](https://docs.aws.amazon.com/prescriptive-guidance/latest/architectural-decision-records/adr-process.html)) | Written here and there | No fixed place, never asked systematically |

### Defects

| Common practice | Today | Gap |
|---|---|---|
| Reporting is easy for users and sends version and device by itself ([Pragmatic Engineer](https://newsletter.pragmaticengineer.com/p/bug-management-that-works-part-1?open=false)) | Crash reports; no "Report a problem" in the app | A wrong number that does not crash reaches nobody |
| Order by harm: security, data loss, availability before everything else, usability later ([GitLab](https://handbook.gitlab.com/handbook/engineering/infrastructure-platforms/developer-experience/bug-prioritization/)) | Sorted by cause (bug, spec gap, factory gap) | Nothing says what is urgent |
| Each defect is fixed or closed honestly, no endless list (same Pragmatic Engineer article) | Closed only with a test and a lesson | None |

### Architecture under changing requirements

| Common practice | Today | Gap |
|---|---|---|
| Begin with one system and split it only when needed ([Fowler](https://www.martinfowler.com/bliki/MonolithFirst.html)) | One app, one Worker, strict modules | None |
| Accepted decision records are not edited but superseded ([AWS](https://docs.aws.amazon.com/prescriptive-guidance/latest/architectural-decision-records/adr-process.html)) | Yes | None |
| Objective checks in CI guard the qualities of the architecture ([Microsoft](https://learn.microsoft.com/en-gb/azure/architecture/guide/design-principles/design-for-evolution)) | Module limits, old and new app versions together | Qualities without a number have no check |
| A changed requirement leads back to the decisions it touches | Left to whoever notices | The line `Holds while:` in our records is our own addition. We found no standard for it |

### Building

| Common practice | Today | Gap |
|---|---|---|
| Small batches merged to one trunk at least daily; unfinished work behind switches ([Atlassian](https://www.atlassian.com/continuous-delivery/continuous-integration/trunk-based-development)) | Small pull requests to `main` | No switches: whatever is in `main` goes out with the next release |
| With AI writing code, throughput rises and stability falls, unless testing, version control and fast feedback are strong ([DORA 2025](https://cloud.google.com/blog/products/ai-machine-learning/announcing-the-2025-dora-report?e=48754805)) | The factory's main investment so far | Releases were the weak link |

### Environments

| Common practice | Today | Gap |
|---|---|---|
| At least one environment apart from production, and **a separate Firebase project for each** ([Firebase](https://firebase.google.com/docs/projects/dev-workflows/overview-environments.md)) | Two projects, two servers, two databases | The `dev` project is named `gym-tracker-testing` |
| A Firebase project id cannot be changed, the shown name can. About 5 to 10 projects on the free plan ([Firebase](https://firebase.google.com/docs/projects/learn-more.md.txt)) | | A right name needs a new project. The limit will matter at the third to fifth product |
| A development app with its own id (`com.myapp.dev`) and name ("MyApp (Dev)") next to the real one ([Expo](https://docs.expo.dev/build-reference/variants/), [Android](https://developer.android.com/build/build-variants.md)) | Test and store app share a package name | They cannot be on one phone; installing one means removing the other, with its data |
| Environments as similar as possible ([12factor](https://12factor.net/dev-prod-parity)) | The same files and workflow for both | None |
| Separate keys | **One AI key for both servers**: `worker.yml` copies the same secret to `dev` and `prod` | Tests can spend the money meant for real users, and a leaked `dev` key has to be replaced in `prod` as well |

**Staging.** Firebase's guide describes one, and asks for "at least one pre-production environment". Critics point out that it slows merging and that its data never quite matches production; they use switches and gradual release instead ([example](https://dev.to/stebunovd/you-might-not-need-staging-8dl)). For one developer without paying users a third copy costs more than it finds. Hence the three conditions in the standard. Cloudflare has offered a separate copy of a server for each branch since September 2026 ([Worker Previews](https://blog.cloudflare.com/worker-previews/)), but previews share the database unless told otherwise ([docs](https://developers.cloudflare.com/workers/previews/resources/index.md)), and the longer-lived kind meant for staging is not out yet. Worth a look when one of the conditions becomes true.

### Development builds on a phone

| Common practice | Today | Gap |
|---|---|---|
| A new build after each merge reaches testers through a service with groups and links ([Firebase App Distribution](https://firebase.google.com/docs/app-distribution/best-practices-distributing-android-apps-to-qa-testers-with-ci-cd)) | Each merge publishes a build under one link | None for one tester. The service is worth it for a group: it also takes [feedback inside the app](https://firebase.google.com/docs/app-distribution) |
| Local stand-ins for Firebase serve automatic tests and trying things without a project ([Emulator Suite](https://firebase.google.com/docs/emulator-suite)) | Tests use made-up users and a throwaway server | None |
| The team uses its own unreleased app first ([Pragmatic Engineer](https://newsletter.pragmaticengineer.com/p/bug-management-that-works-part-1?open=false)) | **The store build was ready for upload before Sergey had seen the app** | Added: nothing goes to a store before he tried it |
| A recording of a scripted run ([Maestro](https://docs.maestro.dev/maestro-flows/workspace-management/record-your-flow), [Android emulator](https://developer.android.com/studio/run/emulator-record-screen)) | The scripts exist, nobody recorded them | Added |
| Google: from 30 September 2026 in four countries, and worldwide from 2027, apps must come from a verified developer. Otherwise only by cable or after a one-time procedure with a day of waiting ([guide](https://developer.android.com/developer-verification/guides), [FAQ](https://developer.android.com/developer-verification/guides/faq)) | Our Play account is verified; the `.dev` package is not registered anywhere | Looked at again in [a separate study](dev-app-on-a-phone.md): register `.dev` in Play Console, with a private key |

### Versions and releases

| Common practice | Today | Gap |
|---|---|---|
| `versionName` is for people, often major.minor.point; `versionCode` only grows ([Android](https://developer.android.com/studio/publish/versioning)) | `0.1.<run number>` for both builds, counted by two workflows | The same number can mean two different commits |
| For apps: major when the product changes noticeably, minor for new functions, patch for repairs ([Runway](https://runway.team/blog/how-why-mobile-app-versioning), [UXCam](https://uxcam.com/blog/app-versioning-best-practices.md)). 0.x means still in the making ([SemVer](https://semver.org/)) | No rule | Added |
| Large teams on fixed trains often use the date as the version (same Runway article) | | Rejected: for one person the size of a change says more than its date |
| A steady rhythm, weekly or every two weeks; what misses it waits ([Thoughtworks](https://www.thoughtworks.com/en-us/insights/blog/mobile/release-mobile-apps-weekly), [Runway](https://www.runway.team/blog/best-practices-for-evolving-your-mobile-app-release-process)) | When someone starts it | Added: weekly, if there is something to release |
| Gradual release; stopping it does not take the version back from those who have it; not available for the first version ([Google Play](https://support.google.com/googleplay/android-developer/answer/6346149?hl=en)) | Planned for the open launch | None |
| The same commit goes from test to production | Server and app are each built from whatever `main` is at that minute | They can come from different commits, and no tag records it |

**First release.** A new personal Google Play account needs a closed test with 12 testers for 14 days in a row before it may open an app to everyone ([Google](https://support.google.com/googleplay/android-developer/answer/14151465)). We learned it while preparing gym-tracker, not before.

## What is our judgement, not a standard

The five names in section 2 of the standard, the wording of the severities and their deadlines, `Holds while:`, the three conditions for staging, 6 months of support for old versions, and two weeks until a feature is judged. They fit one person with agents, and should be corrected by experience.

## Limits

Read on 31 December 2026, partly from stored copies of the pages. The triage part of the Pragmatic Engineer article is behind a paywall. Small teams are described less than large ones in almost every source.
