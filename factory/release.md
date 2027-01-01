<!-- spec: covers=factory/release/** -->
# Releases: one approved change does everything

The rules (when, which number, who decides) are in [lifecycle.md, section 7](lifecycle.md#7-releases-and-versions). This page is how a product gets them.

**The version of a product is the top entry of its `CHANGELOG.md`.** One file holds the number and the notes, so they cannot disagree, and a release is a pull request like any other: the developer approves it, and its merge starts everything else.

| Part | Where | What it does |
|---|---|---|
| The judge | [release.mjs](release/release.mjs), run on the product's pull requests | Accepts only the next patch, minor or major number, notes that are not empty, old entries left as they were, and no other file |
| Their decision | `CHANGELOG.md` is the area `release` in [policy.yaml](decision/policy.yaml) | Every release goes to the developer |
| The release | The product's `release.yml` | Tag, server, app, notes: in this order, all from the tag |

`release.mjs` cannot know whether a change really is only a repair. The author chooses the number, the reviewer compares it with what was merged since the last tag.

## Adding it to a product

Copy from gym-tracker and change the names: `CHANGELOG.md` without entries, `.github/workflows/release.yml`, `scripts/play-release/version.sh`, and the version in `android/app/build.gradle`. Its [release.md](https://github.com/pogodin/gym-tracker/blob/main/docs/ops/release.md) has the picture. Three things are easy to get wrong:

- Keys in a GitHub environment reach a called workflow only when the call names them ([actions/runner#4453](https://github.com/actions/runner/issues/4453)).
- The workflow that deploys `prod` must fail when its key is missing. Skipping is fine only for `dev`.
- The `dev` app needs a build number that grows with every build, not with every release: a phone refuses a lower one.

Then add `CHANGELOG.md` as the area `release` of the product in `policy.yaml`.
