# Decision 0003: Hosting platform for the dashboard and app backends

Status: **accepted** (Sergey, 2026-12-20): **option C, hybrid**: Cloudflare for hosting, server code and data; Firebase only as app SDKs (Auth, push, crash reports). Nothing deployed and no accounts created yet.
Related: [decision 0002: mobile stack](0002-mobile-stack-proposed.md), [dashboard](../../dashboard/README.md), [gym app requirements](https://github.com/pogodin/gym-tracker/blob/master/docs/product/product-requirements.md)

## Context

We want one platform (or as few as possible) for everything the factory runs, now and later, so agents learn one set of tools and Sergey manages few accounts.

Needs:
1. **Dashboard** (now). Static React app over the GitHub API. Must be **private to Sergey** and work from his phone.
2. **Gym app backend** (later). The app is React + Capacitor, offline SQLite, no server today. It will need:
   - an **AI proxy**, so LLM keys never ship in the app, with per-user limits and cost logging;
   - probably **user sign-in** and **cross-device sync / backup** (requirements, open question 6);
   - maybe **push notifications** and **crash reports**.
3. More factory products later, on the same platform.

Constraints: solo founder, near-zero cost at the start, no surprise bills, everything deployable by agents from the repo (CLI / CI).

## Options

- **A. Cloudflare**: Workers (server code), static assets / Pages (sites), D1 (SQLite database), Cloudflare Access (private sites), AI Gateway (LLM proxy features).
- **B. Everything on Google Cloud (GCP)**: Firebase (Auth, Firestore, Hosting, FCM push, Crashlytics, AI Logic) + Cloud Run (server code and the dashboard) + IAP (private dashboard) + Vertex AI (Gemini and Claude models) + Cloud SQL if we want a relational database.
- **C. Hybrid**: A for hosting, server code and data; Firebase **only as SDKs** in the app for sign-in, push and crash reports. Nothing is hosted on Google.
- **D. GitHub only** (Pages + Actions): ruled out, see the end.

## Trade-offs

Prices checked on 2026-12-20 (sources at the end). "Est." marks our own rough estimates.

### 1. Dashboard privacy

| A. Cloudflare | B. GCP |
|---|---|
| Cloudflare Access in front of the site, **GitHub login**, free up to 50 users. No code changes. | Serve the dashboard from Cloud Run with **IAP** turned on directly (no load balancer needed). Login with a **Google account**. Firebase Hosting alone cannot be made private. |

Both work. A is a little simpler and uses the same GitHub identity as the factory. B uses Sergey's Google account.

### 2. Server code (AI proxy, API)

| A. Workers | B. Cloud Run / Cloud Functions |
|---|---|
| Free: 100k requests/day, 10 ms CPU per request (waiting on the LLM is not CPU). Paid: $5/month flat, 10M requests included. | Free per month: 2M requests, 180k vCPU-seconds, 360k GiB-seconds; then pay per use. Needs a billing account (card) from day one. |
| No cold starts. Not full Node: limited memory (128 MB), no long jobs, some npm packages don't fit. | Any container, full Node, long jobs, websockets. **Cold starts** of about 1-3 s when scaled to zero, unless we pay to keep an instance warm. |

B is more capable; A is simpler and faster for small, short requests like an AI proxy.

### 3. Data and sync

| A. D1 | B. Firestore (or Cloud SQL) |
|---|---|
| **SQLite**, same model as the app's local database: shared schema and domain rules. 5 GB free. **Sync logic is ours to write.** | **Firestore**: NoSQL with a ready offline cache and real-time sync, free tier 1 GiB and 50k reads / 20k writes a day. A different data model from the app's SQLite; the app would effectively get a second data layer. **Cloud SQL** (Postgres) has no free tier: from about $8/month plus storage. |

This is B's strongest point: sync comes ready-made. It is also its biggest cost: Firestore's model and SDK spread through the app.

### 4. Sign-in, push, crash reports (mobile fit)

| A. Cloudflare | B. GCP / Firebase |
|---|---|
| No end-user auth, push or crash reporting. Use a library (e.g. Better Auth on D1) or external services. | **Firebase Auth** (Google / Apple / email, free up to 50k monthly users), **FCM** push (free), **Crashlytics**, Analytics, Remote Config. The most complete mobile toolkit. |

Option C closes A's gap: Firebase Auth, FCM and Crashlytics work as app SDKs without hosting anything on Google. The Worker verifies Firebase sign-in tokens.

### 5. AI

| A. Cloudflare | B. GCP |
|---|---|
| Worker calls any LLM API (Claude, Gemini, OpenAI). **AI Gateway** adds caching, rate limits and analytics, free on all plans. Keys are separate accounts with each provider. | **Vertex AI** serves both Gemini and Claude models on one Google bill. **Firebase AI Logic** lets the app call Gemini directly with App Check, no backend at all (Gemini only). |

B is slightly more convenient (one bill, one key system). The LLM price itself is roughly the same everywhere and is by far the biggest cost (see 6).

### 6. Cost at our scale and with growth (est.)

| Stage | A. Cloudflare | B. GCP |
|---|---|---|
| Now: dashboard, 1 user | $0 | $0 (inside free tiers; card on file) |
| Beta: ~100 users, a few thousand AI calls a day | $0, or $5 for the Paid plan | $0 with Firestore; +$10-15/month with Cloud SQL |
| Growth: ~10k monthly / 3k daily users, ~100k API calls a day, sync | about $5-10/month | about $5-20/month (Cloud Run + Firestore reads), more with Cloud SQL |
| **LLM usage at the growth stage** (3k users × 5 calls × ~$0.003) | **about $1,300/month** | **about the same** |

Infrastructure cost is small on both; the LLM bill dominates and does not depend on the platform. What matters more is per-user AI limits, which both can enforce.

### 7. Spend risk

- **A:** the Free plan simply stops at its limits. The Paid plan is a flat $5 plus small per-use fees; no egress fees. Low risk.
- **B:** pay-as-you-go from day one. Google Cloud budgets got **spend caps** (GA, October 2026) that pause eligible services when the budget is reached; Firebase's own caps are still in Preview, can lag several minutes, and don't cover Firestore or Cloud SQL. Much better than before, but a runaway loop on an uncovered service can still cost money.

### 8. Setup and work for agents

- **A:** one Cloudflare account, one scoped API token as a GitHub secret, `wrangler deploy` from CI. Few moving parts.
- **B:** a GCP project, billing account, enabling APIs, IAM roles and service accounts, Workload Identity Federation for GitHub Actions, an OAuth consent screen for IAP, Firebase config in the app. More pieces for agents to get right, and more ways to misconfigure security. Well documented and agents know it, but noticeably heavier.

### 9. Lock-in and operations

- **A:** low. Workers are standard JS (fetch API); D1 is SQLite and can move anywhere.
- **B:** Cloud Run is just containers (portable). Firestore and Firebase SDKs are the sticky part. Operations are mature: logs, monitoring and alerts are excellent, but there are more consoles to look at.

## Summary

| | A. Cloudflare | B. All GCP | C. Hybrid |
|---|---|---|---|
| Dashboard private | ✅ GitHub login | ✅ Google login | ✅ GitHub login |
| AI proxy | ✅ simple, no cold starts | ✅ more powerful, cold starts | ✅ as A |
| Sign-in / push / crashes | ❌ build or add | ✅ ready | ✅ Firebase SDKs |
| Sync | ⚠️ write ourselves, SQLite | ✅ ready, but NoSQL | ⚠️ as A |
| Cost now / growth | $0 / ~$5-10 | $0 / ~$5-20 | as A |
| Spend risk | lowest | medium (caps partial) | low |
| Setup for agents | simplest | heaviest | simple + Firebase SDK setup |
| Accounts to manage | 1 | 1 | 2 |
| Lock-in | low | medium-high (Firestore) | low-medium |

## Recommendation: C (Cloudflare + Firebase SDKs)

- What we need first (private dashboard, AI proxy) is simplest and cheapest on Cloudflare, with the lowest spend risk and the fewest pieces for agents.
- GCP's real advantages are sign-in, push, crash reports and ready sync. The first three we get through Firebase SDKs in C without hosting on Google.
- Sync is the one thing C makes us build ourselves. We accept that for a single SQLite model shared between app and server.

**Choose B instead if** Sergey prefers one vendor and one bill above all, or decides that ready-made Firestore sync is worth a second data model in the app. B is a solid choice; it is heavier to set up, not worse at scale.

## Consequences

- Sergey creates a free Cloudflare account and connects GitHub once. Agents deploy via Wrangler in CI with a scoped token.
- A Firebase project is created only when the app needs sign-in, push or crash reports.
- Workers Paid ($5/month) when the gym app's AI features go to real users or hit the CPU limit.
- Deploys and account creation are separate next steps; none were done as part of this decision.

## Ruled out

- **GitHub only:** Pages on a private repo needs GitHub Pro, the site is still public (access control only on Enterprise Cloud), and there is no backend.
- **Supabase:** good Postgres + auth, but free projects pause when idle and only 2 are free. **Vercel:** Hobby plan is non-commercial. **AWS:** even heavier than GCP for a solo factory.

## Sources

- Cloudflare Workers, D1, KV, R2 pricing: https://developers.cloudflare.com/workers/platform/pricing/
- Cloudflare Zero Trust plans (free up to 50 users): https://www.cloudflare.com/plans/sase-zero-trust/
- Cloudflare Access with GitHub login: https://developers.cloudflare.com/cloudflare-one/integrations/identity-providers/github/
- Cloudflare AI Gateway pricing: https://developers.cloudflare.com/ai-gateway/reference/pricing/
- Firebase Spark vs Blaze: https://firebase.google.com/docs/projects/billing/firebase-pricing-plans
- Firebase spend caps (Preview): https://firebase.google.com/docs/projects/billing/spend-caps
- Google Cloud spend caps GA: https://cloud.google.com/blog/topics/cost-management/google-cloud-spend-caps-now-generally-available
- Cloud Run pricing: https://cloud.google.com/run/pricing
- IAP directly on Cloud Run: https://docs.cloud.google.com/run/docs/securing/identity-aware-proxy-cloud-run
- Cloud SQL db-f1-micro price: https://www.bytebase.com/dbcost/cloudsql/instance/db-f1-micro/
- Identity Platform / Firebase Auth pricing: https://cloud.google.com/identity-platform/pricing
- Claude on Vertex AI: https://docs.cloud.google.com/vertex-ai/generative-ai/docs/partner-models/claude
- GitHub plans: https://docs.github.com/en/get-started/learning-about-github/githubs-plans
