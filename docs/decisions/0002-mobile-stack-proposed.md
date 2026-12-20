# Decision 0002: Mobile tech stack for the gym app

Status: **accepted** (Sergey, 2026-12-20): **keep React + TypeScript + Capacitor**, the stack of the existing app. The ranking below (2026-12-19) is kept for history.
Related: [decision 0001: pilot product](0001-pilot-product-gym-app.md), [gym app requirements](https://github.com/pogodin/gym-tracker/blob/master/docs/product/product-requirements.md), [core concepts](../charter/core-concepts.md)

## Context

- One app, **identical on iOS and Android**. Platform UI differences are expected to be small details.
- The app is the Factory pilot, so the stack must suit agent-driven development and the spec-as-source-of-truth approach.

## Criteria (stressed by Sergey)

1. **Maintainability.**
2. **Easy extension without new bugs.**
3. **Strong modularity:** high cohesion, loose coupling, boundaries that are hard to break by accident.

## Ranking (tentative)

### 1st choice: Kotlin Multiplatform (KMP) with native UI
- Shared business logic in Kotlin; UI written natively per platform (Jetpack Compose on Android, SwiftUI on iOS).
- **Best modularity:** Gradle modules with boundaries enforced by the compiler.
- Logic written once, UI twice. The duplicated UI work is absorbed by AI agents.
- **Keeping the two UIs consistent:** one screen spec, shared acceptance scenarios, and screenshot tests on both platforms. This fits the [spec-as-source-of-truth](../theses/spec-as-source-of-truth.md) thesis: the spec defines the screen, both implementations are checked against it.

### 2nd choice: Flutter
- One codebase and one UI for both platforms, typed Dart.
- Good modularity through packages; golden (screenshot) tests are built in.
- Downside: Dart is less familiar to AI models than Kotlin, Swift or TypeScript.

### Also considered
- **React Native:** TypeScript works very well with AI, but the ecosystem is fragile and modularity depends on discipline rather than tooling.
- **Compose Multiplatform:** shared UI in Kotlin, but iOS support is still maturing.

## What could change the ranking

- The **existing codebase**: its language, structure and how much of it is worth keeping.
- The needs of the **AI-adaptable interface** (see requirements §4): how easily each stack can render a UI from a configuration that the AI edits.

## Codebase review (2026-12-20)

The existing app is **React + TypeScript + Capacitor**, which is not in the ranking above. It is now a fourth candidate. See [existing-code-review.md](https://github.com/pogodin/gym-tracker/blob/master/docs/product/existing-code-review.md), section 7, for the trade-offs.

## Decision (2026-12-20)

Keep **React + TypeScript + Capacitor**, on the condition that it works well on both iPhone and Android. Conditions and follow-ups:
- Verify on a real iPhone and Android phone (Maestro flows on both); risks listed in the review, section 7.
- Upgrade Capacitor 7 → 8.
- Compensate for weak enforced modularity with tooling (lint boundary rules, dependency checker).
- Fix the data-safety issues from the review: template delete wiping history, no migrations, no transactions.
