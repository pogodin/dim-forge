<!-- spec: covers=factory/decision/**,.github/workflows/decision.yml -->
# Who decides: the decision mechanism

**Status: shadow, since 23 December 2026.** Sergey chose to build it and to run it in shadow first. It decides nothing yet. The rules in force are in the [review policy](review-policy.md) (`.github/ai-review/escalate.py`). After about a week he sees the numbers and decides about the constitution and the switch, on one card.

**Why.** Too many of Sergey's cards were about the rules that decide what becomes a card. The rules are program code that is copied to every product, so each refinement is a protected change, twice. Here the rules are a table, changing them safely is something a script can check, and his own answers are the test cases.

## The three steps

```mermaid
flowchart LR
  PR[Pull request] --> F["1. Facts<br/>facts.py reads the diff,<br/>no opinions"]
  F --> C{"2. Constitution<br/>policy.yaml"}
  C -- a line matches --> S[Card for Sergey]
  C -- otherwise --> T{"Table of rules<br/>policy.yaml"}
  T -- owner --> S
  T -- ai-clear --> Q[Reviewer answers<br/>a named question]
  Q -- no clear answer --> S
  Q -- cleared --> M["3. Merge after review<br/>and green checks"]
  T -- report --> D[Merge and a line<br/>in the digest]
  T -- silent --> M
```

1. **Facts** ([facts.py](decision/facts.py)). What the change does, as plain records: "a command changed in a job that holds a secret". Runs from `main`, reads the pull request only through git, runs nothing from it.
2. **Policy** ([policy.yaml](decision/policy.yaml), applied by [decide.py](decision/decide.py)). First the **constitution**: what always goes to Sergey. No rule can lower it. Then the table. Everything that matches counts and the strictest outcome wins, so the order of rows means nothing and one more fact can never lower a result.
3. **Action.** Merge, ask or report. This stays in `.github/ai-review/act.sh` and is not connected yet.

What the AI reviewer may do: ask for changes, raise anything to Sergey, and answer the named question of an `ai-clear` row. It can never lower `owner`, and a question it does not clear goes to Sergey.

When unsure: a fact without a rule, a file that cannot be read and an error in the script all go to Sergey.

## How a rule changes

[rule_change.py](decision/rule_change.py) judges every combination of product, area, kind of fact and flags by the old table and by the new one.

| The change | Without a card? |
|---|---|
| Nothing gets looser | Yes, with a line in the digest |
| Something gets looser, and Sergey marked each such kind of change "did not need me" | Yes, with a line in the digest |
| Something gets looser without his mark | No |
| The constitution changes, or protects fewer files | No |

His marks are read from `main`, so a pull request cannot bring its own permission.

A new kind of fact is code in `facts.py`. For now that is protected, like the rest of the engine. Whether such a change may merge after a replay over past pull requests is part of the decision about the switch.

## His answers become cases

[cases.yaml](decision/cases.yaml) holds them: `his` (must keep reaching him) and `not-needed` (a looser rule is allowed for this kind). Today a line is added by hand and quotes his words. The controls on the dashboard come with the switch.

## Tests

| Level | What it catches | Where |
|---|---|---|
| Acceptance table, in plain words | A promise that stopped being true, from the diff to the decision | [acceptance.md](decision/acceptance.md), `test_acceptance.py` |
| One example for each rule | A rule that means something else than it says | [examples.yaml](decision/examples.yaml) |
| Properties | The constitution holds in every place; one more fact or flag never lowers the outcome | `test_policy.py` |
| Rules broken on purpose | A rule that no example guards | `test_acceptance.py`, `BrokenRules` |
| Facts broken on purpose | A kind of change that silently stops being seen | `test_acceptance.py`, `BrokenFacts` |
| Rule changes | A looser rule that passes as a refinement | `test_policy.py`, `RuleChange` |
| Shadow run | Mistakes on real pull requests | below |

To change a promise: edit the row in `acceptance.md`, the change behind it in `plants.py`, and the rule. The tests say if the three disagree.

## The shadow run

The [decision workflow](../.github/workflows/decision.yml) runs once a day and by hand. For every recent pull request of both products it puts what the new rules would decide beside what really happened, and writes the table to the run's summary. To run it yourself:

```
python3 factory/decision/shadow.py --since 2026-12-23 --product pogodin/dim-forge=. --product pogodin/gym-tracker=../gym-tracker
```

### The first week, 23 to 30 December 2026

53 pull requests, 29 of them were cards. The table as first written asked for 38: every real card, and 9 that the agents had settled. Checked by hand, the 9 had three causes:

| Cause | Pull requests | What changed |
|---|---|---|
| `spec/proof/` appeared after the table was written and counted as "what the product promises" | 5 | its own area; the reviewer answers a question |
| The digest scripts were in the constitution | 3 | the reviewer answers a question |
| A command changed in a job that holds a secret | 1 | nothing: a leaked secret cannot be taken back |

The files of the test keeper had joined the protected files of the rules in force and were missing here; they are in the constitution now. With these changes the table gives 28 cards and 16 questions to the reviewer. Two of the 16 were cards that the reviewer had raised on its own judgement, which it still can. So the switch does not make cards fewer by itself: that takes Sergey's "not needed" marks.

## What it cannot see

- Meaning. A changed behaviour, a paid service or an architecture decision written as ordinary code gives no fact. Only the reviewer can raise it.
- A wrong "yes" of the reviewer to a question. In three [drill](drills.md) runs on 23 December it gave 24 right answers out of 24, on 4 of the 15 questions and on small changes only.
- Code that a workflow reaches through more than one script, or puts together while it runs.
- A library that changes only in the lock file.
