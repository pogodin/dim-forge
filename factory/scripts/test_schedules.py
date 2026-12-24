"""factory/scripts/schedules.py: which scheduled workflows count as late, and which are started again."""
import base64
import io
import json
import re
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import schedules
import yaml

NOW = datetime(2026, 12, 24, 12, tzinfo=timezone.utc)
DAILY = "on:\n  schedule:\n    - cron: '47 2 * * *'\n  workflow_dispatch:\n"
ROOT = Path(__file__).resolve().parents[2]


def ago(hours, now=NOW):
    return (now - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(hours, event="schedule", login="github-actions[bot]"):
    return {"created_at": ago(hours), "event": event, "actor": {"login": login}}


class Judge(unittest.TestCase):
    def judge(self, runs, text=DAILY, state="active", created=1000):
        item = schedules.judge("x.yml", text, {"state": state, "created_at": ago(created)}, runs, NOW)
        return item and item["state"]

    def test_a_start_seven_hours_late_is_normal(self):
        self.assertIsNone(self.judge([run(24 + 7.5)]))
        self.assertEqual(self.judge([run(37)]), "late")

    def test_each_period_has_its_own_limit(self):
        weekly, monthly = DAILY.replace("* * *'", "* * 3'"), DAILY.replace("* * *'", "1 * *'")
        self.assertIsNone(self.judge([run(24 * 7 + 20)], weekly))
        self.assertEqual(self.judge([run(24 * 8 + 1)], weekly), "late")
        self.assertIsNone(self.judge([run(24 * 32)], monthly))
        self.assertEqual(self.judge([run(24 * 34)], monthly), "late")
        self.assertEqual(self.judge([run(40)], DAILY + "    - cron: '0 1 * * 5'\n"), "late")   # the shortest period counts

    def test_never_started_counts_from_the_day_it_was_added(self):
        self.assertIsNone(self.judge([], created=30))
        self.assertEqual(self.judge([], created=40), "late")

    def test_switched_off_and_started_again_are_named(self):
        self.assertEqual(self.judge([run(1)], state="disabled_manually"), "switched off")
        self.assertEqual(self.judge([run(5, "workflow_dispatch")]), "started by the watch")
        self.assertIsNone(self.judge([run(5, "workflow_dispatch", "a-person")]))
        self.assertIsNone(self.judge([], text="on: push\n", created=9000))


class Start(unittest.TestCase):
    def main(self, state="active", text=DAILY, args=("--start",), refuse=False):
        calls = []

        def gh(path, *more):
            calls.append(path)
            if path.endswith("/dispatches"):
                if refuse:
                    raise RuntimeError("refused")
                return None
            if path.endswith("workflows?per_page=100"):
                return {"workflows": [{"path": ".github/workflows/x.yml", "state": state, "created_at": "2026-01-01T00:00:00Z"},
                                      {"path": ".github/workflows/gone.yml", "state": "active", "created_at": "2026-01-01T00:00:00Z"}]}
            if path.endswith("contents/.github/workflows"):
                return [{"name": "x.yml", "path": ".github/workflows/x.yml"}]
            if "/contents/" in path:
                return {"content": base64.b64encode(text.encode()).decode()}
            return {"workflow_runs": []}
        out = io.StringIO()
        with mock.patch.object(schedules, "gh", gh), mock.patch.object(sys, "argv", ["x", "o/a", *args]), redirect_stdout(out), redirect_stderr(io.StringIO()):
            code = schedules.main()
        return code, json.loads(out.getvalue()), [c for c in calls if c.endswith("/dispatches")]

    def test_a_late_one_is_started(self):
        code, items, started = self.main()
        self.assertEqual((code, items[0]["state"], len(started)), (0, "started by the watch", 1))

    def test_reading_alone_starts_nothing(self):
        _, items, started = self.main(args=())
        self.assertEqual((items[0]["state"], started), ("late", []))

    def test_switched_off_or_without_a_manual_start_is_only_reported(self):
        self.assertEqual(self.main(state="disabled_manually")[2], [])
        self.assertEqual(self.main(text=DAILY.replace("  workflow_dispatch:\n", ""))[2], [])

    def test_a_refused_start_fails_the_job(self):
        code, items, _ = self.main(refuse=True)
        self.assertEqual((code, items[0]["state"]), (1, "late"))


class Here(unittest.TestCase):
    def test_every_scheduled_workflow_of_this_repository_can_be_started(self):
        seen = 0
        for path in (ROOT / ".github/workflows").glob("*.yml"):
            text = path.read_text()
            on = (lambda f: f.get("on", f.get(True)))(yaml.safe_load(text))
            if isinstance(on, dict) and "schedule" in on:
                seen += 1
                self.assertEqual(schedules.CRON.findall(text), [c["cron"] for c in on["schedule"]], path.name)
                self.assertTrue(re.search(r"^\s*workflow_dispatch:", text, re.M), path.name)
        self.assertGreater(seen, 4)


if __name__ == "__main__":
    unittest.main()
