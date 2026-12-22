# Research note: testing a mobile product, from unit tests to virtual phones (Dec 2026)

Question from Sergey: can we take the APK, run it on a virtual phone and check it with scenarios, and what is there for iPhone? Background for the [product testing framework](../design/product-testing-framework.md).
Last updated: 2026-12-22. Prices are list prices read on that day.

## Short answer

- **Yes, for both.** An Android emulator runs the real APK. An iPhone simulator runs a special simulator build of the same code, not the file that goes to the App Store.
- **Both are free for a public repository**: GitHub's standard machines, macOS included, are "free and unlimited on public repositories" ([GitHub](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)).
- **Maestro**, which gym-tracker already uses, is still the best fit: one readable scenario format for both platforms, open source, and usable by AI agents. On Android it works today; on iPhone our scenarios first need labels in place of ids (section 6).
- **No paid Apple account is needed until the app must be on real iPhones.**

## 1. Where an app can run

| Place | What runs there | Paid Apple account | Cost | Good for | Misses |
|---|---|---|---|---|---|
| Browser (Playwright) | The web part of a Capacitor app | no | free | Fast journeys on every pull request | Everything native: sign-in, storage, notifications |
| Android emulator | The real APK | not relevant | free on GitHub Linux machines | Checking the exact file users install | Vendor quirks, real speed, locked-screen behaviour |
| iPhone simulator | A simulator build | **no** | free on GitHub macOS machines | Checking that the iPhone version works at all | Real signing, push, performance, camera |
| Own iPhone via Xcode | A build signed with a free account | **no**, but needs a Mac; expires after 7 days, 3 devices ([Apple](https://developer.apple.com/support/compare-memberships)) | free | A quick personal look | Cannot be shared |
| TestFlight, App Store | The release build | **yes** | $99 a year | Testers | |
| Rented real phones | APK, or a signed iPhone build | iPhone: usually yes, for signing | see section 3 | Many models before a large release | |

## 2. Tools that drive the phone

| Tool | Android | iPhone simulator | Real iPhone | Web content inside the app | Verdict |
|---|---|---|---|---|---|
| [Maestro](https://maestro.dev/pricing) | yes | yes | not directly ([BrowserStack guide](https://www.browserstack.com/guide/maestro-real-ios-device-testing)); a third-party [maestro-runner](https://github.com/devicelab-dev/maestro-runner) claims it | Android needs `androidWebViewHierarchy: devtools` ([known issues](https://docs.maestro.dev/troubleshooting/known-issues)) | **Keep** |
| Appium | yes | yes | yes, with signing | strongest support for hybrid apps | Fallback if we need real iPhones or Maestro cannot see something; slower and more code |
| Espresso, XCUITest | one platform each | XCUITest | XCUITest | weak | Two sets of tests; no |
| Detox | React Native only | | | | Does not fit |
| Playwright | browser only | its WebKit is close to Safari, not identical ([guide](https://www.browserstack.com/guide/playwright-ios-automation)) | | | **Keep** for fast journeys |

Published flakiness and speed comparisons come mostly from vendors ([example](https://codersera.com/blog/maestro-vs-appium-vs-detox-2026/)), so they did not weigh in this choice.

## 3. Rented devices

| Service | Price | Note |
|---|---|---|
| Firebase Test Lab | 10 virtual and 5 physical runs a day free | **Shuts down 30 September 2027**; the successor requires billing, and prices change after 30 April 2027 ([Google FAQ](https://firebase.google.com/docs/test-lab/migrate-faq)). Do not build on it |
| [AWS Device Farm](https://aws.amazon.com/device-farm/pricing) | $0.17 per device minute, 1,000 trial minutes | Cheapest way to try real phones occasionally |
| [DeviceCloud](https://md.devicecloud.dev/) | from $25 a month | Runs Maestro files on emulators and simulators; useful only if GitHub machines become too slow |
| [BrowserStack](https://www.browserstack.com/pricing?product=app-automate) | from $199 a month, billed yearly | Real phones, runs Maestro on real iPhones |
| [Maestro Cloud](https://maestro.dev/pricing) | $250 per device a month | |
| [Google Play pre-launch report](https://support.google.com/googleplay/android-developer/answer/9842757?hl=en) | comes with a Play Console account | Automatic crawl on upload; powered by Test Lab, so its future is unclear |

## 4. AI agents as testers

New in 2026: an agent drives a virtual phone itself.

- [Maestro MCP](https://maestro.dev/blog/mobile-ui-testing-with-coding-agents): Claude Code explores the app, then saves the working steps as an ordinary scenario file.
- [agent-device](https://github.com/callstack/agent-device) (MIT): the same idea, simulators and real devices, exports Maestro files.
- [Journeys](https://developer.android.com/studio/gemini/journeys) from Google: scenarios in plain language, Android only.

Agents are good at finding what nobody thought of and at writing scenarios. They are a poor gate: each run costs tokens and the same app can get different verdicts. So: **agents explore and write, scripts decide.**

## 5. iPhone project warning

CocoaPods, the package system in gym-tracker's current `ios/` project, is read-only since December 2026, and Firebase stopped publishing to it in October ([Firebase](https://firebase.google.com/docs/ios/cocoapods-deprecation)). The iPhone project should be regenerated with Swift Package Manager before any iPhone work.

## 6. What we tried on 22 December

Run on GitHub's free machines from a throwaway branch of gym-tracker, with a real Firebase account created by email for each run and deleted at the end.

| Run | Result |
|---|---|
| The APK Sergey installed (`51353b8`), on a virtual Pixel 6 | **Bug caught** in all 3 runs: the banner says "Signed in", Profile still offers "Sign in" |
| The APK with the fix (gym-tracker#46) | First version of the check: passed in 2 of 3 runs, the first one failed on a lost tap. Final version: passed in 2 of 2, each on the first attempt ([run](https://github.com/pogodin/gym-tracker/actions/runs/50954290438)) |
| The same check inside the pull request that adds it (gym-tracker#51) | Passed, 6 minutes on the emulator |
| iPhone simulator, no Apple account | The app built in 3 minutes from a freshly generated project, installed and started. All 9 scenarios failed on their first step: they look for elements by HTML id, and Maestro did not find those on iPhone. A short scenario that looks for the visible label instead passed: it opened the app, tapped "Start workout" and saw the next screen ([run](https://github.com/pogodin/gym-tracker/actions/runs/50955794747)). So the app works there, and the scenarios need labels in place of ids |

The full set of scenarios on the test build takes 13 to 18 minutes because there are more of them.

Lesson about flakiness: a lost tap like that would block pull requests for nothing. The release check therefore repeats its first tap when nothing happens, runs a failed attempt once more from a clean state, and reports that as flaky.
