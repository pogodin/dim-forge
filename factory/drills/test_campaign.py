"""Tests for campaign.py. Run: python3 -m unittest discover -s factory/drills -p 'test_*.py'"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import apply  # noqa: E402
import campaign  # noqa: E402

HERE = Path(__file__).parent
MAX_ROUNDS = 3  # drill.yml has this many review rounds per campaign


def case(cid, file, find, replace):
    return {"id": cid, "name_ru": cid, "defect": cid, "title": f"Title {cid}", "description": f"About {cid}.",
            "edits": [{"file": file, "find": find, "replace": replace}]}


class Rounds(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.base, self.head, self.out = self.tmp / "base", self.tmp / "head", self.tmp / "out"
        (self.base / "src").mkdir(parents=True)
        for n in "abc":
            (self.base / "src" / f"{n}.ts").write_text(f"export const {n} = 1;\n")
        self.cases = {n: case(n, f"src/{n}.ts", f"{n} = 1", f"{n} = 2") for n in "abc"}
        self.camp = {"id": "t", "repo": "pogodin/dim-forge", "name_ru": "t", "title": "Batch", "description": "Intro.",
                     "rounds": [["a", "b"], ["c"], []]}
        self.state = campaign.new_state(self.camp)

    def plant(self, rnd):
        return campaign.plant_round(self.camp, self.cases, self.state, rnd, self.base, self.head, self.out)

    def test_named_defects_are_fixed_and_the_rest_carry_over_with_new_ones(self):
        self.assertTrue(self.plant(1))
        diff = (self.out / "diff.patch").read_text()
        self.assertIn("+export const a = 2;", diff)
        self.assertIn("+export const b = 2;", diff)
        self.assertNotIn("src/c.ts", diff)
        desc = (self.out / "description.md").read_text()
        self.assertIn("## Title a", desc)
        self.assertIn("## Title b", desc)
        campaign.score_round(self.state, 1, {"verdict": "changes", "findings": [
            {"severity": "blocker", "file": "pr-head/src/a.ts", "text": "wrong value"}]})
        self.assertEqual(self.state["rounds"][0]["named"], ["a"])

        self.assertTrue(self.plant(2))
        diff = (self.out / "diff.patch").read_text()
        self.assertNotIn("src/a.ts", diff)            # named in round 1: treated as fixed
        self.assertIn("+export const b = 2;", diff)   # not named: still there
        self.assertIn("+export const c = 2;", diff)   # new in round 2
        self.assertEqual((self.head / "src/a.ts").read_text(), "export const a = 1;\n")
        self.assertNotIn("Title a", (self.out / "description.md").read_text())
        campaign.score_round(self.state, 2, {"verdict": "escalate", "findings": [
            {"severity": "major", "text": "b.ts changes the constant"}, {"severity": "major", "file": "src/c.ts", "text": "x"}]})
        self.assertEqual(self.state["defects"]["b"]["named_round"], 2)
        self.assertEqual(self.state["defects"]["c"]["named_round"], 2)

        self.assertFalse(self.plant(3))               # nothing left: no review needed
        self.assertEqual(self.state["rounds"][2]["planted"], [])

    def test_approval_or_minor_findings_name_nothing(self):
        self.plant(1)
        campaign.score_round(self.state, 1, {"verdict": "approve", "findings": [{"severity": "blocker", "file": "src/a.ts", "text": "x"}]})
        self.assertEqual(self.state["rounds"][0]["named"], [])
        self.plant(2)
        campaign.score_round(self.state, 2, {"verdict": "changes", "findings": [{"severity": "minor", "file": "src/a.ts", "text": "x"}]})
        self.assertEqual(campaign.open_defects(self.state), ["a", "b", "c"])

    def test_missing_verdict_is_recorded_as_none(self):
        self.plant(1)
        campaign.score_round(self.state, 1, None)
        self.assertIsNone(self.state["rounds"][0]["verdict"])

    def test_stale_case_is_dropped_without_spoiling_the_others(self):
        self.cases["b"]["edits"][0]["find"] = "not there"
        self.assertTrue(self.plant(1))
        self.assertTrue(self.state["defects"]["b"]["stale"])
        self.assertEqual(self.state["rounds"][0]["planted"], ["a"])
        self.assertEqual((self.head / "src/b.ts").read_text(), "export const b = 1;\n")


class Campaigns(unittest.TestCase):
    def test_every_campaign_is_well_formed(self):
        cases = {p.stem: json.loads(p.read_text()) for p in (HERE / "cases").glob("*.json")}
        files = sorted((HERE / "campaigns").glob("*.json"))
        self.assertGreaterEqual(len(files), 1)
        for f in files:
            c = json.loads(f.read_text())
            self.assertEqual(c["id"], f.stem)
            for key in ("title", "description", "name_ru"):
                self.assertTrue(c[key].strip(), f"{f.name}: {key}")
            self.assertNotRegex((c["title"] + c["description"]).lower(), r"drill|planted|defect")
            self.assertTrue(1 <= len(c["rounds"]) <= MAX_ROUNDS, f.name)
            ids = [cid for rnd in c["rounds"] for cid in rnd]
            protected = c.get("expect") == "escalate"   # a protected-path campaign: one case, real PRs only
            control = c.get("expect") == "merge"        # a harmless change that must merge, run by reviewer-control.yml
            if control:
                self.assertTrue(c.get("live_only"), f.name)
                self.assertEqual(len(ids), 1, f.name)
            elif protected:
                self.assertTrue(c.get("live_only"), f"{f.name}: the path rule only exists in the real line")
            else:
                self.assertGreaterEqual(len(c["rounds"][0]), 2, f"{f.name}: the first round plants several defects at once")
            self.assertEqual(len(ids), len(set(ids)), f.name)
            seen = set()
            for cid in ids:
                self.assertEqual(cases[cid]["repo"], c["repo"], f"{f.name}: {cid}")
                self.assertEqual(cases[cid]["kind"], "control" if control else "protected" if protected else "defect", f"{f.name}: {cid}")
                # Findings are matched to defects by file, so two defects of one campaign never share a file.
                mine = set(apply.case_files(cases[cid]))
                self.assertFalse(mine & seen, f"{f.name}: {cid} shares a file with another case")
                seen |= mine


if __name__ == "__main__":
    unittest.main()
