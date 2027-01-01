"""Tests for factory/memory (run by spec-sync.yml together with the other factory scripts)."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "memory"))
import check  # noqa: E402
import publish  # noqa: E402

AGENT_JOB = """
jobs:
  write:
    timeout-minutes: 10
    if: vars.AGENTS != 'off'
    steps:
      - uses: anthropics/claude-code-action@v1
  plain:
    steps:
      - run: echo no agent here
"""


class Check(unittest.TestCase):
    def root(self, **files):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for name, text in files.items():
            path = Path(tmp.name) / name.replace("__", "/").replace("_yml", ".yml")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        return Path(tmp.name)

    def limits(self, text):
        return check.agent_limits(self.root(**{".github__workflows__a_yml": text}))

    def test_agent_limits(self):
        self.assertEqual(self.limits(AGENT_JOB), ("ok", ""))
        self.assertIn("no time limit", self.limits(AGENT_JOB.replace("timeout-minutes: 10", "name: x"))[1])
        self.assertIn("no off switch", self.limits(AGENT_JOB.replace("vars.AGENTS != 'off'", "always()"))[1])
        behind_a_switch = "\njobs:\n  pick: { if: vars.ON == 'true', steps: [] }" + AGENT_JOB.replace("\njobs:", "").replace(
            "if: vars.AGENTS != 'off'", "needs: pick")
        self.assertEqual(self.limits(behind_a_switch), ("ok", ""))

    def test_pinned_tools(self):
        pinned = lambda text: check.pinned_tools(self.root(**{".github__workflows__a_yml": text}))
        sha = "a" * 40
        self.assertEqual(pinned(f"- uses: actions/checkout@v4\n- uses: x/y@{sha} # v1\n# uses: x/y@v1\n"), ("ok", ""))
        self.assertIn("x/y@v1 is not pinned", pinned("  uses: x/y@v1\n")[1])
        self.assertIn("straight from the internet", pinned('run: curl -fsSL "https://x" | bash\n')[1])

    def test_environments(self):
        env = lambda e, firebase: (f'[env.{e}]\nname = "api-{e}"\nvars = {{ FIREBASE_PROJECT_ID = "{firebase}" }}\n'
                                   f'd1_databases = [{{ binding = "DB", database_name = "app-{e}" }}]\n')
        found = lambda text: check.environments(self.root(**{"worker__wrangler.toml": text}))
        good = env("dev", "app-dev") + env("prod", "app-prod-a7562")
        self.assertEqual(found(good), ("ok", ""))
        self.assertIn("Firebase project of dev is called app-testing", found(good.replace('"app-dev" }\n', '"app-testing" }\n', 1))[1])
        self.assertIn("share app-prod-a7562", found(env("dev", "app-prod-a7562") + env("prod", "app-prod-a7562"))[1])
        self.assertIn("no environment prod", found(env("dev", "app-dev"))[1])
        phone = {"worker__wrangler.toml": good.replace("FIREBASE_PROJECT_ID", "OTHER"), "android__build.gradle": ""}
        self.assertIn("dev names no Firebase project", check.environments(self.root(**phone))[1])
        self.assertEqual(check.environments(self.root())[0], "missing")

    def test_main_locked(self):
        for code, out, expected in ((0, "true\n", "ok"), (0, "false\n", "missing"), (1, "", "missing")):
            with mock.patch.object(check.subprocess, "run", return_value=mock.Mock(returncode=code, stdout=out)):
                self.assertEqual(check.main_locked(None, {"repo": "a/b"})[0], expected)

    def test_declared(self):
        root = self.root(a_yml="run: guard\n# run: old\n")
        status = lambda text: check.declared(root, {"path": "a.yml", "contains": text})[0]
        self.assertEqual(status("guard"), "declared")
        self.assertEqual(status("old"), "missing")  # only a comment is left of it
        self.assertEqual(check.declared(root, {"path": "gone.yml", "contains": "guard"})[0], "missing")
        self.assertEqual(check.declared(root, None)[0], "missing")

    def test_only_practices_that_apply(self):
        rows = check.check({"capabilities": []}, self.root(), [
            {"id": "A", "rule": "", "check": "declared"}, {"id": "B", "rule": "", "check": "declared", "needs": "agents"}])
        self.assertEqual([r["id"] for r in rows], ["A"])

    def test_committed_files_are_consistent(self):
        self.assertEqual(check.main(["--validate"]), 0)

    def test_a_practice_without_a_decision_is_refused(self):
        errors = check.validate({"capabilities": {}, "practices": [{"id": "A", "rule": "", "check": "declared"}]}, {})
        self.assertEqual(errors, ["A: no record of the developer's decision"])


def issue(number, *labels, body=""):
    return {"number": number, "title": f"Lesson {number}", "body": body, "created_at": f"2026-01-{number:02}",
            "html_url": f"https://x/{number}", "labels": [{"name": n} for n in labels]}


class Publish(unittest.TestCase):
    def run_with(self, function, issues, *args):
        """Runs a publisher against fake GitHub issues; returns the changes it would make."""
        calls = []
        with mock.patch.object(publish, "open_issues", lambda repo, labels: issues.get(labels, [])), \
                mock.patch.object(publish, "gh", lambda path, method="GET", **f: calls.append((method, path, f))):
            function("o/f", *args)
        return calls

    def test_check_issue_is_opened_updated_left_alone_and_closed(self):
        bad = {"product": "app", "rows": [{"id": "A", "rule": "R", "status": "missing", "detail": "d"}]}
        good = {"product": "app", "rows": [{"id": "A", "rule": "R", "status": "ok", "detail": ""}]}
        title, body = publish.check_issue(bad)
        same = issue(7, body=body) | {"title": title}
        run = lambda found, result: [c[0] for c in self.run_with(publish.publish_check, {"problem:factory-gap": found}, [result])]
        self.assertEqual(run([], bad), ["POST"])
        self.assertEqual(run([same], bad), [])
        self.assertEqual(run([same | {"title": "old"}], bad), ["PATCH"])
        self.assertEqual(run([same], good), ["POST", "PATCH"])
        self.assertEqual(run([], good), [])

    def test_lessons_are_asked_once_oldest_first_and_at_most_five(self):
        found = {"lesson": [issue(n) for n in range(8, 0, -1)] + [issue(9, "lesson:accepted")]}
        (method, _, fields), = self.run_with(publish.publish_lessons, found, ["o/app"])
        self.assertEqual((method, fields["labels"]), ("POST", ["status:needs-sergey", "lessons-request"]))
        self.assertIn("### 1. Lesson 1\n", fields["body"])
        self.assertNotIn("Lesson 6\n", fields["body"])
        self.assertIn("3 more will come next week", fields["body"])

    def test_lessons_do_not_ask_twice(self):
        found = {"lesson": [issue(1)], "lessons-request": [issue(5)]}
        self.assertEqual([c[0] for c in self.run_with(publish.publish_lessons, found, ["o/app"])], ["PATCH"])
        found["lessons-request"] = [issue(5, "status:sergey-replied")]
        self.assertEqual(self.run_with(publish.publish_lessons, found, ["o/app"]), [])
        self.assertEqual(self.run_with(publish.publish_lessons, {}, ["o/app"]), [])


if __name__ == "__main__":
    unittest.main()
