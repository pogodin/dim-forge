"""factory/weekly/collect.sh against the fake `gh` of the digest test: real numbers, or a stopped run, never a false zero."""
import json
import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_digest_collect import FAKE_GH, ago, issue, pull

SCRIPT = Path(__file__).resolve().parents[1] / "weekly" / "collect.sh"
# The same fake, which also answers for the repository itself: "o/private" is private, everything else public.
GH = FAKE_GH.replace('key = path', 'if path.count("/") == 2:\n    print(json.dumps({"private": path == "repos/o/private"}))\n    sys.exit()\nkey = path', 1)


def merged(number, hours=2, open_for=4):
    return {**pull(number, ago(hours)), "created_at": ago(hours + open_for), "closed_at": ago(hours), "updated_at": ago(hours)}


class Collect(unittest.TestCase):
    def run_script(self, data, repos="o/a", refuse=""):
        with tempfile.TemporaryDirectory() as tmp:
            gh = Path(tmp, "gh")
            gh.write_text(GH)
            gh.chmod(gh.stat().st_mode | stat.S_IEXEC)
            Path(tmp, "data.json").write_text(json.dumps(data))
            env = {**os.environ, "PATH": f"{tmp}:{os.environ['PATH']}", "REPOS": repos, "DATA": f"{tmp}/data.json", "REFUSE": refuse}
            return subprocess.run(["bash", str(SCRIPT)], env=env, capture_output=True, text=True)

    def facts(self, data, **more):
        done = self.run_script(data, **more)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_numbers(self):
        week = 24 * 7
        facts = self.facts({
            "pulls:closed:": [merged(1), merged(2, open_for=8), merged(3, hours=week + 5), {**merged(4), "merged_at": None}],
            "pulls:open:": [{**merged(5), **pull(5, labels=["needs-decision"])}, merged(6)],
            "issues:open:status:needs-sergey": [issue(7, ago(900)), issue(8, ago(1), pull_request={})],
            "issues:open:idea": [issue(9, ago(900))],
            "issues:open:kaizen": [issue(10, ago(900))],
            "issues:all:problem": [
                issue(11, ago(3), labels=["problem:product-bug"], state="open", body="Found by: nightly"),
                issue(12, ago(900), ago(3), state="closed"),
                issue(13, ago(900), state="open"),
                issue(14, ago(900), ago(800), state="closed"),
                issue(15, ago(3), ago(1), labels=["test-keeper"], state="closed"),
            ],
            "issues:all:mutation": [issue(16, ago(900)), {**issue(17, ago(2)), "title": "Mutation score: a, 2026-12-28: 78.2% (971 of 1242), floor 75%"}],
        })
        self.assertEqual(facts["metrics"], {
            "merged_prs": 2, "merged_by_repo": {"o/a": 2}, "median_hours_open_to_merge": 6, "waiting_for_decision": 1,
            "waiting_for_sergey": 1, "problems_found": 2, "problems_fixed": 2, "problems_open": 2, "escaped_defects": 1,
            "factory_gaps": 0, "defects_by_finder": {"nightly": 1},
            "mutation_score": [{"repo": "o/a", "percent": 78.2, "noticed": 971, "total": 1242, "floor": 75}], "open_ideas": 1, "open_kaizen": 1})
        self.assertEqual(facts["pull_requests_not_read"], [])

    def test_a_busy_week_is_read_to_its_start(self):
        data = {"pulls:closed:": [{**merged(n), "body": "long text " * 50} for n in range(450)] + [merged(n, hours=24 * 8) for n in range(450, 900)]}
        self.assertEqual(self.facts(data)["metrics"]["merged_prs"], 450)

    def test_a_private_repository_gives_its_ideas_but_not_its_pull_requests(self):
        data = {"issues:open:idea": [issue(1, ago(1))]}
        facts = self.facts(data, repos="o/a o/private", refuse="repos/o/private/pulls")
        self.assertEqual(facts["pull_requests_not_read"], ["o/private"])
        self.assertEqual([i["repo"] for i in facts["ideas"]], ["o/a", "o/private"])

    def test_a_refused_call_stops_the_run(self):
        for path in ("repos/o/a/pulls", "repos/o/a/issues"):
            with self.subTest(path):
                done = self.run_script({}, refuse=path)
                self.assertNotEqual(done.returncode, 0)
                self.assertEqual(done.stdout, "")


if __name__ == "__main__":
    unittest.main()
