"""Tests for .github/ai-review/captions.sh: no card with a changed screen that nobody described.

Run: python3 -m unittest discover -s factory/scripts -p 'test_*.py'
"""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / ".github/ai-review/captions.sh"


def words(screen, text="the button is green"):
    return {"screen": screen, "title_ru": "Экран", "text": text, "text_ru": text and "кнопка зелёная"}


class Captions(unittest.TestCase):
    def check_words(self, ui_changes, screens, extra=None, verdict="escalate", rounds="0", **result):
        review = {"verdict": verdict, "summary": "two\nlines", "decision": {"title": "t"}, **result}
        if ui_changes is not None:
            review["decision"]["ui_changes"] = ui_changes
        with tempfile.NamedTemporaryFile("r") as out:
            subprocess.run(["bash", str(SCRIPT)], check=True, capture_output=True, env={
                **os.environ, "GITHUB_OUTPUT": out.name, "RESULT": json.dumps(review), "SCREENS": screens,
                "ROUNDS": rounds, "EXTRA": json.dumps({"ui_changes": extra}) if extra is not None else ""})
            return dict(line.split("=", 1) for line in out.read().splitlines())

    def test_all_described(self):
        self.assertEqual(self.check_words([words("a"), words("b")], "a b")["missing"], "")

    def test_the_field_left_out(self):
        self.assertEqual(self.check_words(None, "a b")["missing"], "a b")

    def test_one_screen_left_out_or_empty(self):
        self.assertEqual(self.check_words([words("a"), words("b", "")], "a b c")["missing"], "b c")

    def test_the_second_answer_fills_the_gap_and_keeps_the_first(self):
        out = self.check_words([words("a", "first")], "a b", extra=[words("a", "second"), words("b")])
        self.assertEqual(out["missing"], "")
        decision = json.loads(out["result"])["decision"]
        self.assertEqual([(w["screen"], w["text"]) for w in decision["ui_changes"]], [("a", "first"), ("b", "the button is green")])
        self.assertEqual(decision["title"], "t")

    def test_still_missing_after_the_second_answer(self):
        self.assertEqual(self.check_words(None, "a", extra=[])["missing"], "a")
        self.assertEqual(self.check_words(None, "a", extra=[words("other")])["missing"], "a")

    def test_a_review_that_goes_back_to_the_author_needs_no_words(self):
        self.assertEqual(self.check_words(None, "a", verdict="changes"), {})
        self.assertEqual(self.check_words(None, "a", missing_pictures=True), {})
        self.assertEqual(self.check_words(None, "a", verdict="changes", rounds="3")["missing"], "a")   # becomes a card


if __name__ == "__main__":
    unittest.main()
