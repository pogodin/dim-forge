"""factory/digest/collect.sh against a fake `gh`: what it counts, and that a refused call is never a quiet day."""
import json
import os
import stat
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / "digest" / "collect.sh"
FAKE_GH = """#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
path = next(a for a in args if a.startswith(("repos/", "search/")))
q = dict(args[i + 1].split("=", 1) for i, a in enumerate(args) if a == "-f")
if path.startswith("search/") or path in os.environ["REFUSE"].split():
    sys.exit("gh: refused (HTTP 403)")
if "/actions/" in path or "/contents/" in path:   # schedules.py: two workflows, both added long ago and never started
    import base64
    names = os.environ.get("SCHEDULED", "").split()
    if path.endswith("contents/.github/workflows"):
        print(json.dumps([{"name": n, "path": ".github/workflows/" + n} for n in names]))
    elif "/contents/" in path:
        print(json.dumps({"content": base64.b64encode(b"on:\\n  schedule:\\n    - cron: '1 2 * * *'\\n").decode()}))
    elif "/runs" in path:
        print(json.dumps({"workflow_runs": []}))
    else:
        print(json.dumps({"workflows": [{"path": ".github/workflows/" + n, "state": "active", "created_at": "2026-01-01T00:00:00Z"} for n in names]}))
    sys.exit()
key = path.split("/")[-1] + ":" + q.get("state", "") + ":" + q.get("labels", "")
items = json.load(open(os.environ["DATA"])).get(key, [])
page, size = int(q.get("page", 1)), int(q["per_page"])
print(json.dumps(items[(page - 1) * size : page * size]))
"""


def ago(hours):
    return (datetime.now(timezone.utc) - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")


def pull(number, merged=None, labels=()):
    return {"number": number, "title": f"PR {number}", "body": "<!-- x -->What\n changed", "merged_at": merged,
            "labels": [{"name": n} for n in labels]}


def issue(number, created, closed=None, labels=(), **more):
    return {"number": number, "title": f"Issue {number}", "body": None, "created_at": created, "closed_at": closed,
            "labels": [{"name": n} for n in labels], **more}


class Collect(unittest.TestCase):
    def run_script(self, data, refuse="", status_updated=None):
        with tempfile.TemporaryDirectory() as tmp:
            gh = Path(tmp, "gh")
            gh.write_text(FAKE_GH)
            gh.chmod(gh.stat().st_mode | stat.S_IEXEC)
            Path(tmp, "data.json").write_text(json.dumps(data))
            Path(tmp, "status.json").write_text(json.dumps({"updated": status_updated} if status_updated else {}))
            env = {**os.environ, "STATUS_FILE": f"{tmp}/status.json", "PATH": f"{tmp}:{os.environ['PATH']}", "REPOS": "o/a", "DATA": f"{tmp}/data.json", "REFUSE": refuse}
            return subprocess.run(["bash", str(SCRIPT)], env=env, capture_output=True, text=True)

    def test_status_page_is_stale_only_when_old_and_changes_merged_since(self):
        data = {"pulls:closed:": [pull(1, ago(2)), pull(2, ago(30)), pull(3, ago(200))]}

        def page(updated):
            done = self.run_script(data, status_updated=updated)
            self.assertEqual(done.returncode, 0, done.stderr)
            return json.loads(done.stdout)["status_page"]

        old = page(ago(100))
        self.assertEqual((old["days_old"], old["merged_since"], old["stale"]), (4, 2, True))
        fresh = page(ago(20))
        self.assertEqual((fresh["days_old"], fresh["merged_since"], fresh["stale"]), (0, 1, False))
        self.assertIsNone(page(None))                      # no date in the file: say nothing

    def test_old_status_page_with_nothing_merged_since_is_not_stale(self):
        done = self.run_script({"pulls:closed:": [pull(1, ago(200))]}, status_updated=ago(100))
        self.assertEqual(json.loads(done.stdout)["status_page"]["stale"], False)

    def test_a_schedule_that_did_not_start_is_named(self):
        with mock.patch.dict(os.environ, SCHEDULED="proof.yml"):
            late = self.facts({})["schedules"]
        self.assertEqual([(s["repo"], s["file"], s["state"]) for s in late], [("o/a", "proof.yml", "late")])
        self.assertEqual(self.facts({})["schedules"], [])

    def facts(self, data):
        done = self.run_script(data)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def numbers(self, facts, key):
        return [i["number"] for i in facts[key]]

    def test_counts_only_what_belongs(self):
        facts = self.facts({
            "pulls:closed:": [pull(1, ago(2)), pull(2, ago(30)), pull(3), pull(4, ago(1), ["rules:changed-without-sergey"]), pull(5, ago(1), ["merged:by-the-rules"])],
            "pulls:open:": [pull(5, labels=["needs-decision"]), pull(6)],
            "issues:open:status:needs-sergey": [issue(7, ago(90)), issue(8, ago(90), labels=["must-read"]), issue(9, ago(1), pull_request={})],
            "issues:all:problem": [issue(10, ago(3)), issue(11, ago(90), ago(3)), issue(12, ago(90))],
        })
        self.assertEqual(self.numbers(facts, "merged"), [1, 4, 5])
        self.assertEqual(facts["merged"][0], {"repo": "o/a", "number": 1, "title": "PR 1", "summary": "What changed"})
        self.assertEqual(self.numbers(facts, "waiting_for_decision"), [5])
        self.assertEqual(self.numbers(facts, "waiting_for_sergey"), [7, 8])
        self.assertEqual(self.numbers(facts, "must_read_unanswered"), [8])
        self.assertEqual(self.numbers(facts, "problems_found"), [10])
        self.assertEqual(self.numbers(facts, "problems_fixed"), [11])
        self.assertEqual(facts["rules_changed_without_sergey"][0]["url"], "https://github.com/o/a/pull/4")
        self.assertEqual([m["url"] for m in facts["merged_by_the_rules"]], ["https://github.com/o/a/pull/5"])

    def test_the_test_keepers_report(self):
        def report(body):
            facts = self.facts({"issues:all:test-keeper": [
                {**issue(9, ago(3), body=body), "title": "Test keeper: a, 2026-12-23: 8 of 15 new breaks noticed", "html_url": "u"}]})
            return facts["test_keeper"][0]
        found = report("sum\n\nNew tests: https://github.com/o/a/pull/7\n\n## Breaks")
        self.assertEqual((found["seen"], found["total"], found["tests_pr"]), ("8", "15", "https://github.com/o/a/pull/7"))
        self.assertIsNone(report("No new tests this time.")["tests_pr"])
        self.assertIsNone(report(None)["tests_pr"])

    def test_reads_more_than_one_page(self):
        facts = self.facts({"pulls:closed:": [pull(n, ago(1)) for n in range(1, 131)]})
        self.assertEqual(len(facts["merged"]), 130)

    def test_a_refused_call_stops_the_run(self):
        for path in ("repos/o/a/pulls", "repos/o/a/issues"):
            with self.subTest(path):
                done = self.run_script({}, refuse=path)
                self.assertNotEqual(done.returncode, 0)
                self.assertEqual(done.stdout, "")


if __name__ == "__main__":
    unittest.main()
