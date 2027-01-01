<!-- spec: covers=factory/pipeline.yaml -->
# Pipeline

Machine-readable version: [pipeline.yaml](pipeline.yaml). Background: [charter, section 3](../docs/charter/project-charter.md).

<!-- generated:pipeline-diagram:start (do not edit; run factory/scripts/spec_generate.py) -->
```mermaid
flowchart LR
  spec["1 Requirements & spec<br/>interviewer, spec-writer"]
  spec_gate{{"gate:spec<br/>the developer decides"}}
  spec --> spec_gate
  architecture["2 Architecture<br/>architect"]
  spec_gate --> architecture
  architecture_gate{{"gate:architecture<br/>the developer decides"}}
  architecture --> architecture_gate
  experiments["3 Creative experiments<br/>experimenter"]
  architecture_gate --> experiments
  build["4 Implementation<br/>builder"]
  experiments --> build
  tests["5 Test assignment<br/>builder"]
  build --> tests
  verify["6 Test execution & regression<br/>CI only"]
  tests --> verify
  acceptance["7 Acceptance on device<br/>release"]
  verify --> acceptance
  acceptance_gate{{"gate:acceptance<br/>the developer decides"}}
  acceptance --> acceptance_gate
  release["8 Store release<br/>release"]
  acceptance_gate --> release
  release_gate{{"gate:release<br/>the developer decides"}}
  release --> release_gate
```
<!-- generated:pipeline-diagram:end -->

The diagram above is generated from `pipeline.yaml`, so it always matches it.

Work flows through eight stages. Four of them end at a **gate**: a pull request that waits for the developer. Everything else runs on agents and CI.

| # | Stage | Output | Agents | Gate |
|---|---|---|---|---|
| 1 | Requirements & spec | Spec PR in the product repo (`spec/`) | interviewer, spec writer | **gate:spec** |
| 2 | Architecture | Architecture note and decision records | architect | **gate:architecture** |
| 3 | Creative experiments | Throwaway prototypes; the developer picks one | experimenter | a pick, no gate |
| 4 | Implementation | Small builder PRs | builders (2–3 in parallel) | none |
| 5 | Test assignment | Tests and scenarios with the code, each seen to fail on a broken app; weakening one is the developer's decision | builders | none |
| 6 | Test execution & regression | Green CI on every PR | GitHub Actions only | none |
| 7 | Acceptance on device | Test builds on the developer's phones | release agent | **gate:acceptance** |
| 8 | Store release | Production release with rollback plan | release agent | **gate:release** |

## Rules

- **Checker is separate from doer.** Checks run in GitHub Actions. `spec/` is protected: a builder PR that touches it fails CI unless it carries `gate:spec`.
- **No human merges.** An independent AI reviewer merges PRs on consensus and escalates direction-changing ones to the developer as a short before/after. See [review-policy.md](review-policy.md).
- **Small loops.** One builder PR covers one slice and stays reviewable.
- **Trail.** Every decision is a PR review or a decision record, so any agent can resume.
- **Kaizen.** A weekly review proposes factory changes as PRs to this repo.
