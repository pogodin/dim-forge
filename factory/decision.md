<!-- spec: covers=factory/decision/**,.github/workflows/decision.yml -->
# Who decides: the decision mechanism

**In force since 31 December 2026** (decision [0008](../docs/decisions/0008-decision-mechanism.md)). It ran in shadow from 23 December. The [review policy](review-policy.md) says what happens around it: review, merge, cards.

**Why.** Too many of the owner's cards were about the rules that decide what becomes a card. The rules used to be program code, so each refinement was a protected change. Here they are a table, changing them safely is something a script can check, and their own answers are the test cases.

## The three steps

```mermaid
flowchart LR
  PR[Pull request] --> F["1. Facts<br/>facts.py reads the diff,<br/>no opinions"]
  F --> C{"2. Constitution<br/>policy.yaml"}
  C -- a line matches --> S[Card for the owner]
  C -- otherwise --> T{"Table of rules<br/>policy.yaml"}
  T -- owner --> S
  T -- ai-clear --> Q[Reviewer answers<br/>a named question]
  Q -- no clear answer --> S
  Q -- cleared --> M["3. Merge after review<br/>and green checks"]
  T -- report --> D[Merge and a line<br/>in the digest]
  T -- silent --> M
```

1. **Facts** ([facts.py](decision/facts.py)). What the change does, as plain records: "a command changed in a job that holds a secret". Runs from `main`, reads the pull request only through git, runs nothing from it.
2. **Policy** ([policy.yaml](decision/policy.yaml), applied by [decide.py](decision/decide.py)). First the **constitution**: what always goes to the owner. No rule can lower it. Then the table. Everything that matches counts and the strictest outcome wins, so the order of rows means nothing and one more fact can never lower a result.
3. **Action.** [ai-review.yml](../.github/workflows/ai-review.yml) runs the first two steps, asks the reviewer the questions, and `act.sh` merges, asks the owner or labels the pull request for the digest.

What the AI reviewer may do: ask for changes, raise anything to the owner, and answer the named question of an `ai-clear` row. It can never lower `owner`, and a question it does not answer with a plain "yes" goes to the owner, with its words on the card.

When unsure: a fact without a rule, a file that cannot be read and an error in the script all go to the owner.

Who "the owner" is for a pull request is not in the policy: [people.json](decision/people.json) names one person for each product and one for the factory ([owners.md](owners.md)).

## How a rule changes

[rule_change.py](decision/rule_change.py) judges every combination of product, area, kind of fact and flags by the old table and by the new one. For the patterns it does not guess which files they catch: any two patterns count as overlapping, so a pattern put before a stricter area, or two areas that change places, count as looser. That sends them a harmless edit now and then, and never lets a harmful one through.

| The change | Without a card? |
|---|---|
| Nothing gets looser | Yes, with a line in the digest |
| Something gets looser, and the owner marked each such kind of change "not mine" | Yes, with a line in the digest |
| Something gets looser without their mark | No |
| A question to the reviewer is dropped or worded differently | Only with their mark |
| The words next to "Не моё" on their card change | No |
| A product is added or removed | No: which of its files are protected is theirs |
| The constitution changes, or protects fewer files | No |

Their marks are read from `main`, or from the pull request itself when they carry their signature. So one pull request can bring the mark and the rule it allows, and nobody can write a mark for them.

A mark covers what they saw and nothing riskier: one made on a job without a secret does not allow a looser rule for a job with one. It counts only for the product of its card, so the looser rule names that `product`, and it still leaves them a line in the digest. A new kind of fact is code in `facts.py`, which is protected like the rest of the engine.

## Their answers become cases

A card that a rule or the reviewer sent has a box **"Не моё"** ("not mine") next to Approve. It names the kinds of change it is about. With the press:

1. the dashboard signs those kinds of change with a key that agents do not have, and writes the finished line in a comment on the pull request;
2. the author agent copies the line into [cases.yaml](decision/cases.yaml) and may loosen exactly that rule in the same pull request;
3. [marks.py](decision/marks.py) checks the signature, `rule_change.py` checks that nothing else got looser, and it merges with a line in the digest.

When a point of the constitution sent the card, the mark is only collected: the point itself changes by a card of its own. Expect that often. In the shadow week most cards came from the constitution, so marks alone remove few cards; a narrower constitution removes more.

## Tests

| Level | What it catches | Where |
|---|---|---|
| Acceptance table, in plain words | A promise that stopped being true, from the diff to the decision | [acceptance.md](decision/acceptance.md), `test_acceptance.py` |
| One example for each rule | A rule that means something else than it says | [examples.yaml](decision/examples.yaml) |
| Properties | The constitution holds in every place; one more fact or flag never lowers the outcome | `test_policy.py` |
| Rules broken on purpose | A rule that no example guards | `test_acceptance.py`, `BrokenRules` |
| Facts broken on purpose | A kind of change that silently stops being seen | `test_acceptance.py`, `BrokenFacts` |
| Rule changes and their signature | A looser rule that passes as a refinement, a mark they did not give | `test_policy.py`, `RuleChange`, `Marks` |
| What the merge script does with the answer | A question without a clear "yes" that merges | `factory/scripts/test_ai_review.py` |
| Drills | A wrong "yes" of the reviewer | [drills.md](drills.md) |

To change a promise: edit the row in `acceptance.md`, the change behind it in `plants.py`, and the rule. The tests say if the three disagree.

## The shadow week, 23 to 30 December 2026

53 pull requests, 29 of them were cards. The table as first written asked for 38: every real card, and 9 that the agents had settled. Checked by hand, the 9 had three causes:

| Cause | Pull requests | What changed |
|---|---|---|
| `spec/proof/` appeared after the table was written and counted as "what the product promises" | 5 | its own area; the reviewer answers a question |
| The digest scripts were in the constitution | 3 | the reviewer answers a question |
| A command changed in a job that holds a secret | 1 | nothing: a leaked secret cannot be taken back |

The files of the test keeper had joined the protected files of the rules in force and were missing here; they are in the constitution now. With these changes the table gives 28 cards and 16 questions to the reviewer. Two of the 16 were cards that the reviewer had raised on its own judgement, which it still can. So the switch does not make cards fewer by itself. On the day of the switch the rules were also run over the 40 past pull requests that the old rules kept as proof: 38 go to the owner by the rules alone. gym-tracker#44 had gone to them on the reviewer's own judgement, as it would now. The commit of dim-forge#40 no longer exists, so it could not be run; it changed `act.sh`, which is protected.

## What it cannot see

- Meaning. A changed behaviour, a paid service or an architecture decision written as ordinary code gives no fact. Only the reviewer can raise it.
- A wrong "yes" of the reviewer to a question. In three [drill](drills.md) runs on 23 December it gave 24 right answers out of 24, on 4 of the 15 questions and on small changes only.
- Code that a workflow reaches through more than one script, or puts together while it runs.
- A library that changes only in the lock file.
