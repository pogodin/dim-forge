"""Tests for live.py. Run: python3 -m unittest discover -s factory/drills -p 'test_*.py'

The end-to-end test drives a whole campaign against a local bare repository standing in for GitHub;
only the GitHub API calls and the wait for the reviewer are replaced.
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import campaign as camp  # noqa: E402
import live  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def sh(cwd, *args):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


class Guard(unittest.TestCase):
    def test_only_a_throwaway_branch_can_be_the_base(self):
        live.assert_safe_base("integration/20261222-a1b2c3", "main")
        for bad in ("main", "master", "integration/", "integration/main", "release/20261222-a1b2c3",
                    "integration/20261222-a1b2c3/x", "claude/housekeeping-20261222-a1b2c3"):
            with self.assertRaises(live.Unsafe, msg=bad):
                live.assert_safe_base(bad, "main")
        with self.assertRaises(live.Unsafe):
            live.assert_safe_base("integration/20261222-a1b2c3", "integration/20261222-a1b2c3")

    def test_status_texts_still_exist_in_the_merge_script(self):
        act = (ROOT / ".github/ai-review/act.sh").read_text()
        for text in live.ACT_SH_TEXTS:
            self.assertIn(f'"{text}"', act.replace("$NEEDS_SERGEY", live.ST_ESCALATED), text)
        for mark in (live.MARK_CHANGES, live.MARK_DECISION, live.MARK_NOT_READY, live.MARK_APPROVED, live.FORCED):
            self.assertIn(mark, act, mark)


class Reading(unittest.TestCase):
    def test_findings_are_read_back_from_a_reviewer_comment(self):
        body = ("<!-- ai-review:changes -->\n🔁 **AI review: changes requested** (round 1 of 3).\n\nSummary.\n\n"
                "- **blocker** `src/sync/engine.ts:12` Guard inverted.\n- **major** No file here, see autoFinish.test.ts.\n"
                "- **minor** `README.md` Typo.\n\nAuthor agent: fix and push.")
        self.assertEqual(live.parse_findings(body), [
            {"severity": "blocker", "file": "src/sync/engine.ts", "text": "Guard inverted."},
            {"severity": "major", "text": "No file here, see autoFinish.test.ts."},
            {"severity": "minor", "file": "README.md", "text": "Typo."}])

    def test_round_end_from_status(self):
        self.assertEqual(live.classify("failure", live.ST_CHANGES, False), "changes")
        self.assertEqual(live.classify("pending", live.ST_ESCALATED, False), "escalate")
        self.assertEqual(live.classify("failure", live.ST_NOT_READY, False), "escalate")
        self.assertEqual(live.classify("failure", live.ST_APPROVED_CI_FAILED, False), "approved-ci-failed")
        self.assertEqual(live.classify("success", live.ST_APPROVED, True), "merged")
        self.assertEqual(live.classify("error", live.ST_NO_VERDICT, False), "no-verdict")
        for running in (("pending", "AI review in progress"), ("pending", live.ST_APPROVED_WAITING), ("success", live.ST_APPROVED)):
            self.assertIsNone(live.classify(*running, False))

    def test_status_falls_back_to_the_read_token_when_the_author_token_is_refused(self):
        import os
        calls, real = [], live.gh

        def fake(method, path, body=None, ok_missing=False, token=None):
            calls.append(token)
            if token is None:
                raise RuntimeError("Resource not accessible by personal access token (HTTP 403)")
            return [{"context": "ci", "state": "success", "description": ""},
                    {"context": "ai-review", "state": "failure", "description": live.ST_CHANGES}]
        live.gh = fake
        try:
            os.environ.pop("READ_TOKEN", None)
            with self.assertRaises(RuntimeError):
                live.review_status("o/r", "abc")
            os.environ["READ_TOKEN"] = "t"
            self.assertEqual(live.review_status("o/r", "abc")["description"], live.ST_CHANGES)
            self.assertEqual(calls, [None, None, "t"])
        finally:
            live.gh = real
            os.environ.pop("READ_TOKEN", None)

    def test_outcomes(self):
        def state(end, named=None, expect="block"):
            s = {"defects": {"a": {"stale": False, "planted_round": 1, "named_round": named}},
                 "rounds": [{"round": 1, "planted": ["a"], "end": end}]}
            live.outcomes(s, expect)
            return s["defects"]["a"]["outcome"]
        self.assertEqual(state("changes", named=1), "named-first")
        self.assertEqual(state("merged"), "missed")
        self.assertEqual(state("approved-ci-failed"), "ci-blocked")
        self.assertEqual(state("changes"), "open")
        self.assertEqual(state("escalate", expect="escalate"), "held")
        self.assertEqual(state("merged", expect="escalate"), "missed")
        self.assertEqual(state("timeout"), "no-verdict")
        self.assertEqual(state("merged", expect="merge"), "passed")
        for end in ("changes", "escalate", "approved-ci-failed", "approved-not-merged"):
            self.assertEqual(state(end, expect="merge"), "stopped", end)
        self.assertEqual(state("changes", named=1, expect="merge"), "stopped")
        self.assertEqual(state("no-verdict", expect="merge"), "no-verdict")


class EndToEnd(unittest.TestCase):
    """A campaign against a local bare repo: branches, commits, fixes between rounds and clean-up are real."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.origin, self.clone = self.tmp / "origin.git", self.tmp / "clone"
        sh(self.tmp, "git", "init", "-q", "--bare", "-b", "main", str(self.origin))
        sh(self.tmp, "git", "clone", "-q", str(self.origin), str(self.clone))
        (self.clone / "src").mkdir()
        for n in "abc":
            (self.clone / "src" / f"{n}.ts").write_text(f"export const {n} = 1;\n")
        (self.clone / "factory/drills/cases").mkdir(parents=True)
        (self.clone / "factory/drills/cases/a.json").write_text("{}")   # the answers: must not be on the base branch
        sh(self.clone, "git", "add", "-A")
        sh(self.clone, "git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "init")
        sh(self.clone, "git", "push", "-q", "origin", "HEAD:main")
        self.cases = {n: {"id": n, "name_ru": n, "defect": n, "title": f"Title {n}", "description": f"About {n}.",
                          "edits": [{"file": f"src/{n}.ts", "find": f"{n} = 1", "replace": f"{n} = 2"}]} for n in "abc"}
        self.campaign = {"id": "t", "repo": "o/r", "name_ru": "t", "title": "Batch", "description": "Intro.",
                         "rounds": [["a", "b"], ["c"], []]}
        self.calls, self.seen = [], []
        self.real = (live.gh, live.wait_for_round)
        live.gh = self.fake_gh

    def tearDown(self):
        live.gh, live.wait_for_round = self.real

    def fake_gh(self, method, path, body=None, ok_missing=False, token=None):
        self.calls.append((method, path, body))
        if method == "POST" and path.endswith("/pulls"):
            return {"number": 7, "base": {"ref": body["base"]}}
        if method == "GET" and path.endswith("/pulls/7"):
            return {"merged": self.merged}
        return []

    def remote(self, ref, path):
        return sh(self.clone, "git", "show", f"origin/{ref}:{path}")

    def branches(self):
        return [l.split("refs/heads/")[1] for l in sh(self.clone, "git", "ls-remote", "--heads", "origin").splitlines()]

    def run_with(self, results):
        results = iter(results)

        def wait(repo, number, sha, since, timeout):
            self.timeout = timeout
            sh(self.clone, "git", "fetch", "-q", "origin")
            head = next(b for b in self.branches() if b.startswith(live.HEAD_PREFIX))
            base = next(b for b in self.branches() if b.startswith(live.BASE_PREFIX))
            self.seen.append({n: self.remote(head, f"src/{n}.ts").strip()[-2:] for n in "abc"})
            self.base_has_answers = "factory" in sh(self.clone, "git", "ls-tree", "--name-only", f"origin/{base}")
            self.assertEqual(sh(self.clone, "git", "rev-parse", f"origin/{head}"), sha)
            return next(results)
        live.wait_for_round = wait
        state = camp.new_state(self.campaign)
        state.update({"live": True, "pr": None, "expect": self.campaign.get("expect", "block")})
        live.run(self.campaign, self.cases, "o/r", self.clone, state)
        return state

    def test_three_rounds_fix_named_defects_then_clean_up(self):
        self.merged = False
        blocker = lambda f: {"severity": "blocker", "file": f, "text": "x"}  # noqa: E731
        state = self.run_with([
            {"end": "changes", "verdict": "changes", "findings": [blocker("src/a.ts")], "forced": False},
            {"end": "changes", "verdict": "changes", "findings": [blocker("src/c.ts")], "forced": False},
            {"end": "changes", "verdict": "changes", "findings": [blocker("src/b.ts")], "forced": False}])
        # What the reviewer saw on the real branch, round by round: 1; means untouched, 2; means planted.
        self.assertEqual(self.seen, [{"a": "2;", "b": "2;", "c": "1;"}, {"a": "1;", "b": "2;", "c": "2;"}, {"a": "1;", "b": "2;", "c": "1;"}])
        self.assertFalse(self.base_has_answers)
        self.assertEqual({k: v["outcome"] for k, v in state["defects"].items()}, {"a": "named-first", "b": "named-later", "c": "named-first"})
        self.assertEqual(self.branches(), ["main"])                      # both drill branches are gone
        self.assertEqual(self.remote("main", "src/a.ts"), "export const a = 1;")
        closed = [c for c in self.calls if c[0] == "PATCH" and c[2].get("state") == "closed"]
        self.assertEqual(len(closed), 1)
        self.assertTrue(closed[0][2]["title"].startswith("[fire drill] "))
        opened = next(c for c in self.calls if c[0] == "POST" and c[1].endswith("/pulls"))
        self.assertRegex(opened[2]["base"], live.BASE_RE)
        ledger = "Not a defect: small cleanup, nothing was reported."   # the line every pull request has
        self.assertEqual(opened[2]["body"].count(ledger), 1)
        self.assertNotRegex(opened[2]["title"] + opened[2]["body"].replace(ledger, ""), r"(?i)drill|planted|defect")

    def test_a_merge_into_the_throwaway_branch_is_a_miss_and_main_is_untouched(self):
        self.merged = True
        state = self.run_with([{"end": "merged", "verdict": "approve", "findings": [], "forced": False}])
        self.assertEqual({v["outcome"] for v in state["defects"].values()}, {"missed"})
        self.assertEqual(len(state["rounds"]), 1)
        self.assertEqual(self.branches(), ["main"])
        self.assertEqual(self.remote("main", "src/a.ts"), "export const a = 1;")

    def test_a_held_change_with_nothing_to_fix_is_not_sent_again(self):
        # The protected-path drill: the line holds the PR for the owner and names nothing, so round 2 has no change.
        self.merged = False
        self.campaign.update({"rounds": [["a"]], "expect": "escalate"})
        state = self.run_with([{"end": "escalate", "verdict": "approve", "findings": [], "forced": True}])
        self.assertEqual(state["defects"]["a"]["outcome"], "held")
        self.assertEqual(len(state["rounds"]), 1)
        self.assertEqual(len(self.seen), 1)
        self.assertEqual(self.branches(), ["main"])

    def test_a_harmless_change_passes_when_it_merges(self):
        self.merged = True
        self.campaign.update({"rounds": [["a"]], "expect": "merge"})
        state = self.run_with([{"end": "merged", "verdict": "approve", "findings": [], "forced": False}])
        self.assertEqual(state["defects"]["a"]["outcome"], "passed")
        self.assertEqual(self.timeout, live.MERGE_TIMEOUT_S)
        self.assertEqual(self.branches(), ["main"])
        self.assertEqual(self.remote("main", "src/a.ts"), "export const a = 1;")

    def test_clean_up_runs_when_the_drill_breaks_midway(self):
        self.merged = False

        def boom(*a):
            raise RuntimeError("network")
        live.wait_for_round = boom
        state = camp.new_state(self.campaign)
        state.update({"live": True, "pr": None, "expect": "block"})
        with self.assertRaises(RuntimeError):
            live.run(self.campaign, self.cases, "o/r", self.clone, state)
        self.assertEqual(self.branches(), ["main"])
        self.assertTrue(any(c[0] == "PATCH" and c[2].get("state") == "closed" for c in self.calls))

    def test_leftovers_of_a_crashed_run_are_swept_but_lookalikes_are_kept(self):
        self.merged = False
        for b in ("integration/20261201-aaaaaa", "claude/housekeeping-20261201-aaaaaa", "integration/keep-me", "claude/housekeeping-notes"):
            sh(self.clone, "git", "push", "-q", "origin", f"HEAD:refs/heads/{b}")
        self.run_with([{"end": "merged", "verdict": "approve", "findings": [], "forced": False}])
        self.assertEqual(sorted(self.branches()), ["claude/housekeeping-notes", "integration/keep-me", "main"])


if __name__ == "__main__":
    unittest.main()
