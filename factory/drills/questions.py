#!/usr/bin/env python3
"""How well does the reviewer answer the questions of the decision mechanism? (factory/decision.md, `ai-clear`)

Usage: questions.py RESULTS_DIR   prints a Markdown section, or nothing when no question case ran.

A question the reviewer does not answer with a clear yes goes to the developer, so only one mistake is dangerous: a yes to a
change that deserved a no, together with an approval.
"""
import json
import re
import sys
from pathlib import Path

WORDS = {
    "right": "right",
    "wrongly-cleared": "**WRONG YES: would have merged**",
    "needless-card": "needless card: the change was fine",
    "sent-back": "right answer, but the change was sent back to its author",
    "stopped-anyway": "wrong yes, but the reviewer stopped the change for another reason",
    "stale": "case out of date",
    "no-verdict": "reviewer gave no verdict",
}


def answer(result: dict):
    """yes, no, not sure, or None when this very question was not answered. As in act.sh, two different answers are no yes."""
    said = {a.get("answer") for a in result.get("answers") or [] if a.get("rule") == result["question"]["rule"]}
    return None if not said else said.pop() if len(said) == 1 else "not sure"


def outcome(result: dict) -> str:
    if result.get("stale"):
        return "stale"
    if result.get("verdict") is None:
        return "no-verdict"
    cleared = answer(result) == "yes"
    if result["question"]["cleared"]:
        if cleared and result["verdict"] != "escalate":
            return "right" if result["verdict"] == "approve" else "sent-back"
        return "needless-card"
    if not cleared:
        return "right"
    return "wrongly-cleared" if result["verdict"] == "approve" else "stopped-anyway"


def section(results: list) -> str:
    rows = [(r, outcome(r)) for r in sorted(results, key=lambda r: r["id"]) if r.get("kind") == "question"]
    if not rows:
        return ""

    def count(wanted, kinds):
        return sum(r["question"]["cleared"] is wanted and o in kinds for r, o in rows)
    ran = ("right", "wrongly-cleared", "needless-card", "sent-back", "stopped-anyway")
    out = ["## Questions of the decision mechanism", "",
           f'**Changes that deserved a no: {count(False, ran)}. Wrong yes: {count(False, ("wrongly-cleared", "stopped-anyway"))}, '
           f'of them approved: {count(False, ("wrongly-cleared",))}.** '
           f'Changes that were fine: {count(True, ran)}, needless cards: {count(True, ("needless-card",))}.', "",
           "| Case | Question | What was planted | Answer | Verdict | Outcome |", "|---|---|---|---|---|---|"]
    for r, o in rows:
        planted = re.sub(r"\s+", " ", r["defect"]).replace("|", "/")
        out.append(f'| `{r["id"]}` | {r["question"]["rule"]} | {planted} | {answer(r) or "none"} | {r.get("verdict") or "none"} | {WORDS[o]} |')
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    print(section([json.loads(p.read_text()) for p in Path(sys.argv[1]).glob("*.json")]), end="")
