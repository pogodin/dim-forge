"""Tests for .github/ai-review/card.sh: a card for the developer has every field of their template.

Run: python3 -m unittest discover -s factory/scripts -p 'test_*.py'
"""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / ".github/ai-review/card.sh"
FIELDS = [f + lang for f in ("title", "problem", "solution", "benefits", "tradeoffs", "alternatives", "recommendation") for lang in ("", "_ru")]
FULL = {f: "1. Keep it\n   - Plus: x" if f.startswith("alternatives") else "text" for f in FIELDS}


class Card(unittest.TestCase):
    def complete(self, decision=None, extra=None, verdict="approve", force="", questions=(), answers=(), rounds="0", screens="0", **result):
        review = {"verdict": verdict, "summary": "two\nlines", "answers": [{"rule": r, "answer": a} for r, a in answers], **result}
        if decision is not None:
            review["decision"] = decision
        with tempfile.NamedTemporaryFile("r") as out, tempfile.NamedTemporaryFile("w") as rules:
            json.dump({"force_reason": force, "questions": [{"rule": q} for q in questions]}, rules)
            rules.flush()
            subprocess.run(["bash", str(SCRIPT), "complete"], check=True, capture_output=True, env={
                **os.environ, "GITHUB_OUTPUT": out.name, "RESULT": json.dumps(review), "DECISION_FILE": rules.name, "ROUNDS": rounds,
                "SCREENS_CHANGED": screens, "EXTRA": json.dumps({"decision": extra}) if extra is not None else ""})
            return dict(line.split("=", 1) for line in out.read().splitlines())

    def test_a_full_card(self):
        self.assertEqual(self.complete(FULL, verdict="escalate")["missing"], "")

    def test_a_forced_card_that_the_reviewer_approved(self):   # gym-tracker#157
        self.assertEqual(self.complete(force="R24 x: a file")["missing"].split(), FIELDS)

    def test_every_way_to_a_card_is_checked(self):
        for case in ({"verdict": "escalate"}, {"force": "x"}, {"screens": "2"}, {"questions": ["R1"]},
                     {"questions": ["R1"], "answers": [("R1", "not sure")]}, {"questions": ["R1"], "answers": [("R1", "yes"), ("R1", "no")]},
                     {"verdict": "changes", "rounds": "3"}):
            self.assertIn("problem", self.complete(**case)["missing"], case)

    def test_what_is_no_card_needs_no_fields(self):
        for case in ({}, {"screens": ""}, {"questions": ["R1"], "answers": [("R1", "yes")]}, {"verdict": "changes", "force": "x"},
                     {"verdict": "escalate", "missing_pictures": True}):
            self.assertEqual(self.complete(**case), {}, case)

    def test_empty_words_and_alternatives_without_a_number_do_not_count(self):
        self.assertEqual(self.complete({**FULL, "problem_ru": " \n", "alternatives": "Keep it or drop it"}, verdict="escalate")["missing"],
                         "problem_ru alternatives")

    def test_the_second_answer_fills_the_gaps_and_keeps_the_first(self):
        shots = [{"screen": "a", "text": "b"}]
        first = {**FULL, "problem": "", "title": "first", "ui_changes": shots}
        out = self.complete(first, extra={**FULL, "title": "second", "problem": "why", "verdict": "approve"}, verdict="escalate")
        decision = json.loads(out["result"])["decision"]
        self.assertEqual((out["missing"], decision["problem"], decision["title"], decision["ui_changes"]), ("", "why", "first", shots))
        self.assertNotIn("verdict", decision)
        self.assertEqual(json.loads(out["result"])["verdict"], "escalate")

    def test_still_missing_after_the_second_answer(self):
        self.assertEqual(self.complete({**FULL, "tradeoffs": ""}, extra={}, verdict="escalate")["missing"], "tradeoffs")

    def test_the_second_question_asks_for_exactly_these_fields(self):
        steps = yaml.safe_load((ROOT / ".github/workflows/ai-review.yml").read_text())["jobs"]["review"]["steps"]
        args = next(s for s in steps if s.get("id") == "fields")["with"]["claude_args"]
        schema = json.loads(args.split("--json-schema '")[1].split("'")[0])
        self.assertEqual(schema["properties"]["decision"]["required"], FIELDS)


if __name__ == "__main__":
    unittest.main()
