"""get-shots.sh finds the screenshot checks here and in a product that calls the shared workflow.

Run: python3 -m unittest discover -s factory/scripts -p 'test_*.py'
"""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / ".github/ai-review/get-shots.sh"
FAKE_GH = """#!/usr/bin/env python3
import subprocess, sys
query = sys.argv[sys.argv.index("--jq") + 1]
sys.exit(subprocess.run(["jq", "-r", query, "CHECKS"]).returncode)
"""


def check(id, name, conclusion, suite=1):
    return {"id": id, "name": name, "status": "completed", "conclusion": conclusion,
            "app": {"slug": "github-actions"}, "check_suite": {"id": suite}}


class GetShots(unittest.TestCase):
    def run_with(self, *checks):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "checks.json").write_text(json.dumps({"check_runs": checks}))
            (tmp / "gh").write_text(FAKE_GH.replace("CHECKS", str(tmp / "checks.json")))
            (tmp / "gh").chmod(0o755)
            env = {**os.environ, "PATH": f"{tmp}:{os.environ['PATH']}", "REPO": "o/app", "PR": "1", "HEAD_SHA": "abc",
                   "SHOTS_WAIT": "-1", "GITHUB_OUTPUT": str(tmp / "out")}
            run = subprocess.run(["bash", str(SCRIPT), str(tmp / "pictures")], env=env, capture_output=True, text=True)
            out = tmp / "out"
            return run.stdout + (out.read_text() if out.exists() else "")

    def test_both_forms_of_the_name_are_found(self):
        for prefix in ("", "ui-shots / "):
            with self.subTest(prefix=prefix):
                self.assertIn("no pictures needed", self.run_with(check(1, prefix + "shoot", "success"), check(2, prefix + "publish", "skipped")))
                self.assertIn("did not pass", self.run_with(check(1, prefix + "shoot", "failure"), check(2, prefix + "publish", "skipped")))
                self.assertIn("could not store", self.run_with(check(1, prefix + "shoot", "success"), check(2, prefix + "publish", "failure")))

    def test_a_check_with_a_similar_name_does_not_count(self):
        self.assertIn("gave no result", self.run_with(check(1, "other / shoot", "success"), check(2, "other / publish", "skipped")))

    def test_publish_of_another_workflow_does_not_count(self):
        self.assertIn("gave no result", self.run_with(check(1, "ui-shots / shoot", "success"), check(2, "publish", "skipped", suite=2)))


if __name__ == "__main__":
    unittest.main()
