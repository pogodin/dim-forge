# Decision 0003: One hosting platform for the dashboard and app backends

Status: **proposed** (2026-12-20), to be approved at the architecture gate.
Related: [decision 0002: mobile stack](0002-mobile-stack-proposed.md), [dashboard](../../dashboard/README.md), [gym app requirements](https://github.com/pogodin/gym-tracker/blob/master/docs/product/product-requirements.md)

## Context

We want one platform for everything the factory runs, now and later, so agents learn one set of tools and Sergey manages one account.

Needs:
1. **Dashboard** (now). Static React app that talks to the GitHub API. Must be **private to Sergey**, open from his phone, ideally with GitHub sign-in.
2. **Gym app backend** (later). The app is React + Capacitor with offline SQLite and no server today. It will need:
   - an **AI proxy**: calls to an LLM API, so API keys never ship in the app;
   - probably **user sign-in** and **cross-device sync / backup**;
   - maybe push notifications.
3. More factory products later, on the same platform.

Constraints: solo founder, near-zero cost at the start, no surprise bills, agent-friendly (everything deployable from the repo by CLI / CI).

## Options

Prices checked on 2026-12-20 (sources at the end).

| | **Cloudflare** | **Firebase (Google)** | **GitHub only** |
|---|---|---|---|
| Static hosting | Pages / Workers static assets: free, unlimited requests | Hosting: free quota on Spark | Pages: private repo needs GitHub Pro; site is always public |
| Make the dashboard private | **Cloudflare Access** in front of the site, GitHub login, free up to 50 users. No code changes | No edge gate. Static files stay public; sign-in must be built into the app | Access-controlled Pages only on Enterprise Cloud |
| Server code (AI proxy, API) | Workers. Free: 100k requests/day, 10 ms CPU per request (waiting on the LLM does not count as CPU). Paid: $5/month, 10M requests included | Cloud Functions. **Requires Blaze** (pay-as-you-go, card on file) even inside the free quota | None (Actions is CI, not a server) |
| Database / sync | **D1 = SQLite** (5 GB free). Same model as the app's local SQLite. Sync logic is ours to write | **Firestore**: NoSQL with built-in offline cache and real-time sync. Different model from the app's SQLite | None |
| User sign-in | No built-in end-user auth. Use a library (e.g. Better Auth on D1) or an external provider | **Firebase Auth**: Google / Apple / email ready-made, free up to 50k monthly users | None |
| Mobile extras | None | Push (FCM), Crashlytics, Analytics, Remote Config | None |
| Cost control | Free plan just stops at limits. Paid plan is flat $5 + small usage fees | Blaze has budget **alerts**, not hard caps (spend caps exist only for some products) | Free |
| Lock-in | Low: Workers are standard JS/TS (fetch API), D1 is SQLite | Higher: Firestore data model and SDK spread through the app | n/a |

**Briefly ruled out:** Supabase (Postgres + auth, good, but free projects pause after inactivity and only 2 are free); Vercel (Hobby plan is non-commercial); AWS / Google Cloud directly (too much setup for a solo factory).

## Recommendation: Cloudflare as the main platform

1. **Dashboard:** deploy from `dashboard/` on every merge to `main` (Workers static assets or Pages). Put **Cloudflare Access** in front with a GitHub-login policy allowing only Sergey. Cost: $0. Later, a small Worker can hold the GitHub token server-side so the phone browser stores nothing.
2. **Gym backend:** one Worker as the API. It holds LLM keys, adds per-user rate limits and logs cost per call (fits the factory's cost tracking). D1 for accounts and sync, because it is SQLite like the app, so the schema and domain rules can be shared.
3. **Sign-in:** decide when the app actually needs accounts (requirements, open question 6). Default: Better Auth on Workers + D1. If that proves costly, use Firebase Auth **only as an identity provider** (free) and verify its tokens in the Worker.
4. **Push / crash reports:** if needed, add the Firebase SDKs (FCM, Crashlytics) to the app alone. They work without hosting anything on Firebase.

Why not Firebase as the main platform: the biggest pluses (ready-made auth and sync) matter only once the app has accounts, while the minuses hit today: no way to gate the dashboard without building auth, Functions need a card-on-file plan without hard caps, and Firestore would replace the app's SQLite model. Its useful parts (Auth, FCM, Crashlytics) can still be used piecemeal.

Why not GitHub only: no private hosting on personal plans and no backend at all.

## Consequences

- Sergey creates a free Cloudflare account and connects GitHub once (the only manual step). Agents then deploy via Wrangler in CI with a scoped API token stored as a GitHub secret.
- Upgrade to Workers Paid ($5/month) when the gym app's AI features go to real users or hit the 10 ms CPU limit.
- Writing sync ourselves is extra work compared with Firestore. Accepted for the shared SQLite model and low lock-in; revisit if sync becomes the bottleneck.
- Nothing is deployed and no accounts are created until this decision is approved.

## Sources

- Cloudflare Workers, D1, KV, R2 pricing: https://developers.cloudflare.com/workers/platform/pricing/
- Cloudflare Zero Trust plans (free up to 50 users): https://www.cloudflare.com/plans/sase-zero-trust/
- Cloudflare Access with GitHub login: https://developers.cloudflare.com/cloudflare-one/integrations/identity-providers/github/
- Firebase Spark vs Blaze: https://firebase.google.com/docs/projects/billing/firebase-pricing-plans
- Identity Platform / Firebase Auth pricing: https://cloud.google.com/identity-platform/pricing
- GitHub plans (Pages on private repos, access-controlled Pages): https://docs.github.com/en/get-started/learning-about-github/githubs-plans
