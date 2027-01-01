# Research: a development version on the phone beside the production one

Asked by Sergey on 31 December 2026: do Android developers really make a second app with another name, or has Android thought of something built in, perhaps newer? Only recent sources, Google's own first.

## Answer

**Yes, a second app built from the same code, with its own package name, is the standard way, and it is what Google recommends.** Android has no separate "development slot". Support for this is in the build tool: one line (`applicationIdSuffix`) gives the development build another package name. We found no newer mechanism that replaces it.

- Google's build guide says the suffix is "useful when you want to have both the debug and the release build on the same device, because no two apps can have the same application ID" ([Android, updated 24 December 2026](https://developer.android.com/build/build-variants)).
- Google's own sample app does it: [Now in Android](https://github.com/android/nowinandroid/blob/main/build-logic/convention/src/main/kotlin/com/google/samples/apps/nowinandroid/NiaBuildType.kt) gives the debug build `.debug`.
- So do large open apps, by their current build files: [Signal](https://github.com/signalapp/Signal-Android/blob/main/app/build.gradle.kts) (`.staging`), [Thunderbird](https://github.com/thunderbird/thunderbird-android/blob/main/app-thunderbird/build.gradle.kts) (`.debug`, `.daily`, `.beta`), [Element X](https://github.com/element-hq/element-x-android/blob/develop/app/build.gradle.kts) (`.debug`, `.nightly`).
- Expo recommends the same for cross-platform apps ([July 2026](https://expo.dev/blog/app-variants-side-by-side.md)), and [Capacitor's guide](https://capacitorjs.com/docs/v8/guides/environment-specific-configurations), the framework of gym-tracker, uses the same suffix.

## The alternatives

| Option | Beside the production app? | What it is good for |
|---|---|---|
| **Own package name by suffix** | **Yes** | Daily trying of `dev` builds |
| Google Play test tracks (internal, closed, open) | No. A phone gets one version, the highest one its owner is [eligible for](https://support.google.com/googleplay/android-developer/answer/9845334?hl=en) | Checking the exact file that people will get, on `prod` |
| Google Play [internal app sharing](https://support.google.com/googleplay/android-developer/answer/9844679?hl=en) | Not by itself: it only delivers the file. Links live 60 days, 100 people each | A quick look at one store build |
| [Firebase App Distribution](https://firebase.google.com/docs/app-distribution/troubleshooting?platform=android) | Not by itself: it only delivers the file, and a conflicting app has to be deleted first | Inviting a group to `dev` builds; works together with the suffix |
| [Private space](https://source.android.com/docs/security/features/private-space) (the newest, Android 15) or a second user | Partly: separate data, but it is made for hiding apps, and its apps stop when it is locked. Users report that builds with different signatures [conflict across users](https://discuss.grapheneos.org/d/3271-same-app-different-signatures-two-users-installation-of-app-failing) | Not for development |

The options answer different questions. The suffix decides whether two apps can live together; tracks and App Distribution decide how a file reaches a phone.

## How it fits a Capacitor app with two Firebase projects

- Firebase asks for a separate project per environment, and says debug and release builds "should not share the same Firebase resources" ([updated 18 December 2026](https://firebase.google.com/docs/projects/dev-workflows/general-best-practices)).
- Google sign-in requires every pair of package name and signing fingerprint to be [unique across all projects](https://support.google.com/firebase/answer/6401008?hl=en). A package of its own removes that conflict.
- One suffix on the debug build type is enough. Capacitor's guide uses product flavors, which are needed only for a third variant such as `staging`.
- The code's namespace and Capacitor's `appId` stay unchanged. Test scripts that start the app by package name must change.
- The store build differs from the `dev` build, so the store's internal test stays necessary before release.

## What changed since the standard was written

**Google's developer verification starts its worldwide rollout in January 2027**, over several months ([Google, 19 November 2026](https://developer.android.com/blog/posts/android-developer-verification-2027)). Apps installed by link then need a registered package, or the phone's owner goes through an advanced procedure. Installing by cable is unaffected.

- A developer with a Play account registers such packages there, including those [outside Play](https://developer.android.com/developer-verification/guides/faq). Registration ties a package to a signing key.
- Google's pages do not mention debug builds. Our conclusion: the `.dev` package needs a registration of its own, and a private signing key before it. gym-tracker signs debug builds with a key that is public in the repository, so anyone could sign as it.
- A changed key means deleting and installing the `dev` app once more.

## Limits

Read on 31 December 2026, partly from stored copies. Not tried on a device here: the first `dev` build has to prove in CI that both apps install on one emulator. The note about two users rests on a forum thread.
