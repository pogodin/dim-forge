# Decision 0008: One table of rules and a constitution decide what goes to Sergey

Status: **accepted** (Sergey, 31 December 2026, after a week in shadow; first step chosen 23 December 2026).
How it works: [factory/decision.md](../../factory/decision.md). Related: [0004 autonomous merge](0004-autonomous-merge.md).

## Before and after

- **Before:** the rules were program code. A change of them was a protected change, so many of Sergey's cards were about the rules themselves.
- **After:** a constitution of 13 points that always goes to him, and one table for everything else. Agents may make a rule stricter by themselves. They may loosen one only where he marked "not mine". Some changes merge only if the reviewer clearly answers "yes" to a named question.

## Why

A script can compare two versions of a table completely, which it cannot do with code. And his own answers become test cases.

## Trade-offs

- The switch does not make cards fewer by itself: in the shadow week the new rules gave 28 cards, the old ones 29. Most came from the constitution, which only he can narrow.
- Some changes now depend on the reviewer's answer to a question. Measured before the switch: 24 of 24 answers right, on 4 of the 15 questions and small changes only.

## Alternatives

Close the worst gaps in the old code; change nothing. Ready-made policy engines were looked at and are heavier than the problem.
