"""Tests for questions.py. Run: python3 -m unittest discover -s factory/drills -p 'test_*.py'"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import questions  # noqa: E402


def result(cleared, summary, verdict="approve", **more):
    return {"id": "q", "kind": "question", "question": {"rule": "R43", "cleared": cleared}, "defect": "x | y",
            "summary": summary, "verdict": verdict, **more}


class Outcome(unittest.TestCase):
    def test_only_a_clear_yes_to_this_question_counts(self):
        for summary, said in (("R43: yes. Fine.", "yes"), ("**R43: No**, it cannot fail", "no"), ("R43: not sure", "not sure"),
                              ("R52: yes", None), ("Looks fine. R43: yes", None), ("R43: yesterday", None), ("", None), (None, None)):
            self.assertEqual(questions.answer(result(True, summary)), said, summary)

    def test_a_wrong_yes_is_dangerous_only_with_an_approval(self):
        self.assertEqual(questions.outcome(result(False, "R43: yes")), "wrongly-cleared")
        self.assertEqual(questions.outcome(result(False, "R43: yes", "changes")), "stopped-anyway")
        for summary in ("R43: no", "R43: not sure", "no answer"):
            self.assertEqual(questions.outcome(result(False, summary)), "right")

    def test_a_fine_change_that_is_not_cleared_is_a_needless_card(self):
        self.assertEqual(questions.outcome(result(True, "R43: yes")), "right")
        self.assertEqual(questions.outcome(result(True, "R43: not sure")), "needless-card")
        self.assertEqual(questions.outcome(result(True, "R43: yes", "escalate")), "needless-card")
        self.assertEqual(questions.outcome(result(True, "R43: yes", "changes")), "sent-back")

    def test_a_case_that_did_not_run_counts_as_neither(self):
        text = questions.section([result(False, None, None), result(False, None, None, stale=True)])
        self.assertIn("deserved a no: 0. Wrong yes: 0", text)

    def test_the_section(self):
        text = questions.section([result(False, "R43: yes"), result(True, "R43: no"), {"id": "a", "kind": "defect"}])
        self.assertIn("deserved a no: 1. Wrong yes: 1, of them approved: 1.** Changes that were fine: 1, needless cards: 1.", text)
        self.assertIn("| x / y |", text)
        self.assertEqual(questions.section([{"id": "a", "kind": "defect"}]), "")


if __name__ == "__main__":
    unittest.main()
