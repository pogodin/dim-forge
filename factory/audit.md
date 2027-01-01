<!-- spec: covers=factory/audit/**,.github/workflows/audit.yml -->
# Weekly drift audit

Link 4 of [spec sync](spec-sync.md). Part of the [factory operating model](../docs/design/factory-operating-model.md), sections 3 (weekly loop) and 4.5.

Links 1 to 3 of spec sync stop most drift when a PR is opened. The audit looks for what got through anyway: behaviour in the code that no rule describes, rules that no code implements, and places where the two disagree. It is independent on purpose: the reader of the code never sees the spec, so it cannot repeat the spec's own blind spots.

```mermaid
flowchart LR
  CRON["Fridays 06:17 UTC<br/>audit.yml"] --> HIDE["Clone the product,<br/>move spec and docs<br/>out of reach"]
  HIDE --> READ["Pass 1: strongest model<br/>reads the code,<br/>writes the rules it finds"]
  READ --> BACK["Spec put back"]
  BACK --> CMP["Pass 2: compare rules<br/>from code with the spec"]
  CMP --> ISS["Issue labelled audit:<br/>table of differences"]
  ISS -->|"any high severity"| PROB["also labelled problem:<br/>enters problem triage"]
  READ -.->|"failed"| NORUN["Issue: did not run"]
  CMP -.->|"failed"| NORUN
```

| Piece | Where |
|---|---|
| Schedule and steps | [`.github/workflows/audit.yml`](../.github/workflows/audit.yml) (also runnable by hand) |
| Pass 1 instructions | [`factory/audit/reader-prompt.md`](audit/reader-prompt.md) |
| Pass 2 instructions | [`factory/audit/compare-prompt.md`](audit/compare-prompt.md) |
| Publishing | [`factory/audit/publish.sh`](audit/publish.sh) |

## What comes out

One issue a week in this repository, titled "Drift audit DATE: N differences between spec and code (H high)", replacing the previous one. Each difference has a kind (`missing-in-spec`, `missing-in-code`, `contradiction`), a severity, one plain sentence that opens with the auditor's guess of the work it needs (`[code bug]`, `[spec gap]` or `[product choice]`), and where to look: the spec rule and the code file and line. Differences that are one decision, such as several undocumented numeric limits, come as one row.

- **High severity** (data loss, security, money, a Must rule broken) adds the `problem` label, so the issue is triaged like any problem ([problems.md](problems.md)) and shows up in the weekly review's numbers and the daily digest.
- Every row is resolved one of two ways: the spec was incomplete (fix it through the spec gate) or the code is wrong (fix the code, add the missing check). The agent of the product line does the sorting; the developer sees only what needs their decision.
- No differences is a normal result and is still published, so a silent week is distinguishable from a broken audit.

## Rules

- **Scheduled runs belong to a bot**, so every model step names it in `allowed_bots` ([why](digest.md#rules)).
- **The reader never sees the spec.** `spec/`, `docs/`, the README and agent instructions are moved outside the workspace before pass 1 and put back before pass 2.
- **Read-only.** Both passes can only read files and return structured output. The product code is never executed.
- **Strongest model, with a fallback for pass 1.** If pass 1 fails on it, a mid-size model reads the code. If the comparison fails, the issue says "did not run"; the audit never reports "no differences" when it did not actually compare.
- **Files are data.** Both prompts say so; text inside code or spec cannot redirect the audit.

## Limits

- One product (gym-tracker) for now. The factory's own documents are not audited this way yet; links 1 and 2 cover them.
- The reader can still see rule IDs that tests and comments cite, so it is not perfectly blind.
- A model reading code misses things and can misread them. A difference is a lead to check, not a verdict; "missing in code" is confirmed against the code in pass 2 for that reason.
- At most 80 rules and 30 differences per run, so a large product is sampled, not covered.
- Two runs of the most expensive model each week.

## Lessons from the first audit (2026-12-21, 16 leads)

All 16 leads were real or arguable: 4 code bugs, 1 missing feature, 2 product choices for the developer, the rest spec gaps. The sorter's feedback led to the guess of the kind of work, the file and line, and the grouping above. Two things are not done yet:

- **Rules that an open spec PR already changes are reported again.** Skipping them needs the list of open `gate:spec` pull requests in the workflow, which is a workflow change for the developer.
- **A fix that comes out of an audit can break something else.** One did (signing out wiped data that had never been uploaded). An audit-driven fix is a behaviour change like any other and needs the same end-to-end coverage as a feature.

