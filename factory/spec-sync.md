<!-- spec: covers=factory/scripts/spec_sync.py,factory/scripts/spec_generate.py,factory/scripts/test_spec_sync.py,.github/workflows/spec-sync.yml -->
# Spec sync: keeping the whole spec in step with the code

Part of the [factory operating model](../docs/design/factory-operating-model.md), section 4.5 (the picture is there and on the dashboard Map). Decision: [0005, D3 and D5](../docs/decisions/0005-factory-operating-model.md).

**The spec** is everything in a repository that says what the system is or does: rules, scenarios, screen descriptions, architecture notes, process documents, tables, diagrams. A diagram is one kind of spec item. It gets no mechanism of its own.

**The problem.** A spec that is written once and then left behind becomes wrong, and a wrong spec is worse than none: agents build from it and the developer decides from it.

**The answer.** Every spec item is tied to the code by at least one of four links. Each link is checked by a machine at a fixed moment, so staying in step does not depend on anyone remembering.

| # | Link | Used for | Checked | When it breaks |
|---|---|---|---|---|
| 1 | **Generate** | Items that can be derived from one source: a diagram from a data file, a table from a registry, a data model from a schema | Every PR: regenerate and compare | CI fails; the fix is one command |
| 2 | **Link** | Everything written by hand: sections, paragraphs, tables, hand-drawn diagrams | Every PR: did the code an item describes change without the item? | CI fails until the item is updated or the PR says why it is still true |
| 3 | **Execute** | Rules and scenarios | Every PR: scenarios run as tests; rules and checks must cite each other | CI fails |
| 4 | **Audit** | Whatever the first three missed | Weekly: an independent reader that cannot see the spec reads the code back into rules; they are compared with the spec ([audit.md](audit.md)) | An `audit` issue listing the differences: missing spec or a bug |

Links 1 to 3 stop drift at the door. Link 4 finds drift that got in anyway, including code that no item describes.

## Link 1: generate

A generated block sits between two marker lines and is never edited by hand:

```
<!-- generated:NAME:start (do not edit; run factory/scripts/spec_generate.py) -->
...
<!-- generated:NAME:end -->
```

`python3 factory/scripts/spec_generate.py` rewrites the blocks; with `--check` it fails when a committed block differs. Today in this repo: the pipeline diagram (from `pipeline.yaml`) and the autonomy table (from `autonomy.yaml`). Rule of thumb: if an item can be generated, generate it, because a generated item cannot drift.

## Link 2: link

A hand-written item declares which files it describes, on the line before it:

```
<!-- spec: covers=factory/digest/**,.github/workflows/digest.yml -->
## How the digest is published
```

- What follows the marker is the item: a heading owns its section (the document title owns the whole document), a code fence owns the fenced block (this is how a diagram is linked), anything else owns the paragraph or table up to the next blank line.
- `dir/**` means everything under `dir`; other patterns are shell globs on the full path. Several patterns are separated by commas. Other comment lines, such as the dashboard's `<!-- map: id -->`, may sit between the marker and the item.

On every PR `factory/scripts/spec_sync.py` compares the PR with its base:

1. **Dead link.** A pattern that matches no file fails: the item describes code that is gone. Fix or delete the item.
2. **Stale item.** If files an item covers changed and no line of the item changed, the PR fails. The author has two ways out:
   - update the item in the same PR, or
   - add a line to the PR description: `No spec impact: <reason>` (for example: "tests only", "renamed a variable"). The check then passes, lists the items left as they are, and the AI reviewer judges the reason against the diff like any other claim in the description. A false reason is a finding.
   - Dependabot cannot write that line, and its pull requests only change versions, so the workflow supplies it for them. The AI reviewer still judges the update itself.
3. **Coverage.** It prints how many non-document files are described by at least one item, and which folders are described by none. This is information, not a failure: it is the list from which new spec items get written, and the weekly review tracks the number.

A stale item fails rather than warns on purpose. A warning leaves the decision to whoever happens to notice; a failure forces one explicit sentence from the author, which costs seconds and leaves a record.

## Link 3: execute

Rules carry IDs, scenarios and tests cite them, and CI fails on a rule with no check or a check citing no rule. This lives in the product repositories, where the rules are: each product has a [proof map](testing.md), which also names a planted break that the test of each rule must notice. In this repository the executable part of the spec is small: the unit tests of the factory scripts, of the shared testing tools and of the dashboard.

## Link 4: audit

Weekly, an independent reader that cannot see the spec reads the code and writes down the rules it finds; a second pass compares them with the spec. Each difference is either a gap in the spec or a bug in the code, and the result is published as an issue. Built as the `audit` workflow: [audit.md](audit.md). It covers the product repository; the factory's own documents rely on links 1 and 2.

## Product repositories

The contract is the same in every repository: every spec item has at least one link, and CI enforces links 1 to 3. `spec_sync.py` knows nothing about the factory and works in any repository that uses the marker; a product may also keep its own tool as long as it enforces the same contract. gym-tracker already has the rule trace (link 3), generated module and data-model diagrams (link 1) and a diagram-to-code map with a "no diagram impact" convention (link 2, diagrams only). What it still needs is link 2 for the rest of its spec: screen descriptions and architecture sections.

## Limits

- Link 2 sees that an item was touched, not that it was touched correctly. Whether the new text matches the new code is the reviewer's job, and the weekly audit's.
- A blanket `No spec impact` line covers every stale item in the PR. The check lists them so the reviewer sees exactly what was waved through.
- Coverage counts files, not meaning: a file can be "covered" by an item that says little about it.
