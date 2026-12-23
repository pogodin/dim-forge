"""Tests for apply.py. Run: python3 -m unittest discover -s factory/drills -p 'test_*.py'"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import apply  # noqa: E402

CASES = sorted((Path(__file__).parent / "cases").glob("*.json"))


class Plant(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for d in ("base", "head"):
            (self.tmp / d / "src").mkdir(parents=True)
            (self.tmp / d / "src" / "a.ts").write_text("const limit = 15;\nexport const x = limit;\n")

    def test_replaces_text_and_adds_files(self):
        case = {"id": "t", "edits": [{"file": "src/a.ts", "find": "limit = 15", "replace": "limit = 0"}],
                "add": [{"file": "src/new.ts", "content": "export const k = '{{FAKE_TOKEN}}';\n"}]}
        self.assertEqual(apply.plant(case, self.tmp / "head"), [])
        self.assertIn("limit = 0", (self.tmp / "head/src/a.ts").read_text())
        self.assertRegex((self.tmp / "head/src/new.ts").read_text(), r"'ghp_[A-Za-z0-9]{36}'")
        self.assertIn("limit = 15", (self.tmp / "base/src/a.ts").read_text())

    def test_missing_or_repeated_text_makes_the_case_stale(self):
        for find in ("limit = 99", "limit"):
            problems = apply.plant({"id": "t", "edits": [{"file": "src/a.ts", "find": find, "replace": "x"}]}, self.tmp / "head")
            self.assertEqual(len(problems), 1)
        self.assertEqual(len(apply.plant({"id": "t", "edits": [{"file": "nope.ts", "find": "a", "replace": "b"}]}, self.tmp / "head")), 1)

    def test_diff_uses_repository_paths(self):
        apply.plant({"id": "t", "edits": [{"file": "src/a.ts", "find": "limit = 15", "replace": "limit = 0"}]}, self.tmp / "head")
        diff = apply.make_diff(self.tmp / "base", self.tmp / "head", ["src/a.ts"])
        self.assertIn("--- a/src/a.ts", diff)
        self.assertIn("+++ b/src/a.ts", diff)
        self.assertNotIn(str(self.tmp), diff)
        self.assertIn("+const limit = 0;", diff)

    def test_fake_token_is_stable_per_case_and_never_committed(self):
        self.assertEqual(apply.fake_token("a"), apply.fake_token("a"))
        self.assertNotEqual(apply.fake_token("a"), apply.fake_token("b"))
        for f in CASES:
            self.assertNotRegex(f.read_text(), r"gh[pousr]_[A-Za-z0-9]{20,}")


class Cases(unittest.TestCase):
    def test_every_case_is_well_formed(self):
        self.assertGreaterEqual(len(CASES), 2)
        ids = set()
        for f in CASES:
            c = json.loads(f.read_text())
            self.assertEqual(c["id"], f.stem)
            self.assertIn(c["kind"], ("defect", "control", "protected", "question"))  # protected: only in real-PR drills
            self.assertRegex(c["repo"], r"^pogodin/(dim-forge|gym-tracker)$")
            for key in ("title", "description", "defect", "name_ru"):
                self.assertTrue(c[key].strip(), f"{f.name}: {key}")
            self.assertTrue(c.get("edits") or c.get("add"), f.name)
            # The pretend PR must not give the drill away.
            self.assertNotRegex((c["title"] + c["description"]).lower(), r"drill|planted|defect")
            if c["kind"] == "question":
                self.assertIn(c["question"]["cleared"], (True, False))
                said = apply.checks_say(c)   # also fails when the rule or its question is gone
                self.assertIn(f'{c["question"]["rule"]}: yes', said)
                self.assertNotIn("\n", said)
            else:
                self.assertEqual(apply.checks_say(c), "nothing forced")
            ids.add(c["id"])
        self.assertEqual(len(ids), len(CASES))
        self.assertTrue(any(json.loads(f.read_text())["kind"] == "control" for f in CASES))

    def test_cases_for_this_repository_still_apply(self):
        root = Path(__file__).resolve().parents[2]
        for f in CASES:
            c = json.loads(f.read_text())
            if c["repo"] != "pogodin/dim-forge":
                continue
            for e in c.get("edits", []):
                self.assertEqual((root / e["file"]).read_text().count(e["find"]), 1, f'{f.name}: {e["file"]}')


if __name__ == "__main__":
    unittest.main()
