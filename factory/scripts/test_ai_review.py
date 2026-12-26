"""Tests for .github/ai-review/act.sh: when Sergey gets a card, and when his approval stays valid.

Run: python3 -m unittest discover -s factory/scripts -p 'test_*.py'
The real script runs against a local git repository and a stand-in for the `gh` command.
"""
import base64
import hashlib
import hmac
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ACT = ROOT / ".github/ai-review/act.sh"
KEY = "test-key"
REPO = "o/r"

# Answers `gh api` from a JSON state file and applies labels, comments, statuses and merges to it.
FAKE_GH = r'''#!/usr/bin/env python3
import json, os, re, subprocess, sys
args = sys.argv[2:]
method, jq, path, fields, i, auth = "GET", None, None, {}, 0, ""
while i < len(args):
    a = args[i]
    if a == "-X": method = args[i + 1]; i += 2
    elif a == "--jq": jq = args[i + 1]; i += 2
    elif a in ("-f", "-F"):
        k, v = args[i + 1].split("=", 1); fields[k] = sys.stdin.read() if v == "@-" else v; i += 2
    elif a == "-H": auth = args[i + 1]; i += 2
    elif a == "--paginate": i += 1
    else: path = a; i += 1
f = os.environ["STATE"]; s = json.load(open(f)); path = path.split("?")[0].replace("repos/o/r/", "")
out = {}
if path.startswith("app/"):   # a token for the app's installation: asked for with a signed JWT
    s["asked"] = [path, auth, fields]; out = {"token": "app-token"}
elif method == "GET" and path == "installation":
    if s.get("app_gone"): sys.exit("gh: Not Found (HTTP 404)")
    s["jwt"] = auth.removeprefix("Authorization: Bearer "); out = {"id": 9}
elif method == "GET" and path == "issues/1/events": out = [{"event": e} for e in s.get("events", ["labeled"])]
elif path.startswith("statuses/") and fields["context"] == "factory-verdict":
    s.setdefault("verdicts", []).append([fields["state"], fields["description"], os.environ["GH_TOKEN"]])
elif method == "GET":
    if path == "pulls/1": out = {"title": "T", "merged": s["merged"], "mergeable": s["mergeable"], "head": {"sha": s["head"]}}
    elif path.endswith("/comments"):
        bot = set(s.get("bot", [])); outsider = set(s.get("outsider", []))
        out = [{"body": b, "user": {"login": "github-actions[bot]" if i in bot else "someone-else" if i in outsider else "pogodin"}}
               for i, b in enumerate(s["comments"])]
    elif path.endswith("/statuses"):
        # "stale": GitHub answering with an older status for a moment after a new one was posted.
        if s.get("stale"): out = [{"context": "ai-review", "description": s["stale"].pop(0)}]
        else: out = [{"context": "ai-review", "description": d} for d in reversed(s["statuses"])]
    elif path == "actions/runs": out = {"workflow_runs": [{"workflow_id": 1, "created_at": "1", "check_suite_id": 1, "path": ".github/workflows/ci.yml@refs/heads/x"}]}
    elif path.startswith("contents/"):
        if path in s.get("gone", []): sys.exit("gh: Not Found (HTTP 404)")
    elif path.endswith("/check-runs"):
        out = {"check_runs": [{"name": "check", "status": "completed", "conclusion": s["ci"], "started_at": "1",
                               "app": {"slug": "github-actions"}, "check_suite": {"id": 1}},
                              *({"name": n, "status": "in_progress", "conclusion": None, "started_at": "1",
                                 "app": {"slug": "github-actions"}, "check_suite": {"id": 1}} for n in s.get("running", []))]}
elif path.endswith("/comments"): s.setdefault("bot", []).append(len(s["comments"])); s["comments"].append(fields["body"])
elif path.startswith("statuses/"): s["statuses"].append(fields["description"])
elif path.endswith("/labels"): s["labels"] = sorted({*s["labels"], fields["labels[]"]})
elif "/labels/" in path:
    name = path.split("/labels/")[1].replace("%3A", ":"); s["labels"] = [l for l in s["labels"] if l != name]
elif path.endswith("/merge"):
    if s["merge_errors"]:
        e = s["merge_errors"].pop(0); json.dump(s, open(f, "w")); sys.exit("gh: " + e)
    if s["mergeable"] is False: sys.exit("gh: Pull Request has merge conflicts (HTTP 405)")
    s["merged"] = True
json.dump(s, open(f, "w"))
if jq: sys.stdout.write(subprocess.run(["jq", "-r", jq], input=json.dumps(out), text=True, capture_output=True, check=True).stdout)
'''


class ActSh(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.repo, self.state, self.expected = self.tmp / "repo", self.tmp / "state.json", self.tmp / "expected-checks.txt"
        self.expected.write_text("# always\nci.yml\n")
        (self.tmp / "bin").mkdir()
        gh = self.tmp / "bin/gh"
        gh.write_text(FAKE_GH)
        gh.chmod(0o755)
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("config", "uploadpack.allowAnySHA1InWant", "true")
        self.commit({"list.md": "Rules\n- one\n- two\nNotes\n- three\n", "other.md": "x\n"})
        self.git("checkout", "-q", "-b", "pr")
        self.approved = self.commit({"list.md": "Rules\n- one\n- two\nNotes\n- three\n- mine\n"})
        self.s = {"merged": False, "mergeable": True, "head": self.approved, "ci": "success", "labels": [],
                  "comments": [], "statuses": ["AI review in progress"], "merge_errors": []}

    def git(self, *args, check=True):
        env = {**os.environ, **{f"GIT_{w}_{k}": "t" for w in ("AUTHOR", "COMMITTER") for k in ("NAME", "EMAIL")}}
        return subprocess.run(["git", "-C", str(self.repo), *args], capture_output=True, text=True, check=check, env=env).stdout.strip()

    def commit(self, files):
        for name, text in files.items():
            (self.repo / name).write_text(text)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "c")
        return self.git("rev-parse", "HEAD")

    def main_moves(self, files):
        self.git("checkout", "-q", "main")
        self.commit(files)
        self.git("checkout", "-q", "pr")

    def merge_main(self, resolved=None):
        self.git("merge", "-q", "--no-edit", "main", check=False)
        self.s["head"] = self.commit(resolved) if resolved else self.git("rev-parse", "HEAD")

    def approve(self, sha, key=KEY):
        sig = hmac.new(key.encode(), f"{REPO}#1@{sha}".encode(), hashlib.sha256).hexdigest()
        self.s["comments"].append(f"<!-- decision:approved sha={sha} sig={sig} -->\n✅ **Approved by Sergey** on the dashboard.")

    def pictures(self, sha, **shots):
        """Stores pictures for a commit the way the ui-shots workflow does: older ones of the PR are removed."""
        exists = self.git("branch", "--list", "ui-shots")
        self.git("checkout", "-q", *([] if exists else ["--orphan"]), "ui-shots")
        self.git("rm", "-rfq", "--ignore-unmatch", ".")
        (self.repo / f"pr-1/{sha}").mkdir(parents=True)
        self.commit({f"pr-1/{sha}/manifest.json": sha, **{f"pr-1/{sha}/{n}.png": t for n, t in
                     ((k.replace("_", "-"), v) for k, v in shots.items())}})
        self.git("checkout", "-q", "pr")

    def act(self, mode, verdict="escalate", timeout=None, **env):
        self.state.write_text(json.dumps(self.s))
        result = {"verdict": verdict, "summary": "ok", "findings": [], "missing_pictures": False, "decision": {"title": "t"}}
        r = subprocess.run(["bash", str(ACT), mode], capture_output=True, text=True, timeout=timeout, env={
            **os.environ, "PATH": f"{self.tmp / 'bin'}:{os.environ['PATH']}", "STATE": str(self.state), "GH_TOKEN": "t",
            "MERGE_TOKEN": "m", "REPO": REPO, "PR": "1", "HEAD_SHA": self.s["head"], "RETRY_S": "0", "BASE_REF": "main",
            "GIT_URL": str(self.repo), "DECISION_SIGNING_KEY": KEY, "OWNER_LOGIN": "pogodin", "EXPECTED_CHECKS": str(self.expected), "START_LIMIT_S": "0", "RESULT": json.dumps(result), **env})
        self.s = json.loads(self.state.read_text())
        self.log = r.stdout + r.stderr
        return r.returncode

    def assert_card(self):
        self.assertFalse(self.s["merged"], self.log)
        self.assertIn("needs-decision", self.s["labels"], self.log)
        self.assertIn("<!-- ai-review:decision ", self.s["comments"][-1])

    def assert_back_to_author(self, status, why):
        self.assertFalse(self.s["merged"], self.log)
        self.assertEqual(self.s["labels"], ["status:changes-requested"], self.log)
        self.assertEqual(self.s["statuses"][-1], status)
        self.assertIn(why, self.s["comments"][-1])

    # Keys

    def test_without_the_signing_key_nothing_merges(self):
        self.s.update(statuses=["Needs Sergey's decision"], labels=["needs-decision", "decision:approved"])
        self.approve(self.approved)
        self.assertNotEqual(self.act("approved", DECISION_SIGNING_KEY=""), 0, self.log)
        self.assertFalse(self.s["merged"], self.log)
        self.assertNotIn("decision:approved", self.s["labels"])
        self.assertNotEqual(self.act("review", verdict="approve", DECISION_SIGNING_KEY=""), 0, self.log)
        self.assertFalse(self.s["merged"], self.log)
        self.assertIn("DECISION_SIGNING_KEY is missing", self.s["statuses"][0] + self.s["statuses"][-1])

    def test_without_the_merge_key_nothing_merges(self):
        self.s.update(statuses=["Needs Sergey's decision"], labels=["needs-decision", "decision:approved"])
        self.approve(self.approved)
        for mode, verdict in (("approved", "escalate"), ("review", "approve")):
            self.assertNotEqual(self.act(mode, verdict=verdict, MERGE_TOKEN=""), 0, self.log)
            self.assertFalse(self.s["merged"], self.log)
            self.assertEqual(self.s["statuses"][-1], "Set-up: FACTORY_MERGE_TOKEN is missing")

    # The verdict in the reviewer's own name

    def app(self):
        key = self.tmp / "app.pem"
        subprocess.run(["openssl", "genrsa", "-traditional", "-out", str(key), "2048"], check=True, capture_output=True)
        return {"REVIEWER_APP_KEY": key.read_text().strip(), "REVIEWER_APP_ID": "77"}

    def test_the_app_posts_the_same_result_with_its_own_token(self):
        app = self.app()
        self.assertEqual(self.act("review", verdict="approve", **app), 0, self.log)
        self.assertEqual(self.s["verdicts"], [["pending", "AI approved, waiting for checks", "app-token"], ["success", "AI approved", "app-token"]])
        path, _, fields = self.s["asked"]
        self.assertEqual((path, fields), ("app/installations/9/access_tokens", {"repositories[]": "r", "permissions[statuses]": "write"}))
        head, body, sig = self.s["jwt"].split(".")
        raw = lambda part: base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))
        self.assertEqual(json.loads(raw(body))["iss"], "77")
        (self.tmp / "sig").write_bytes(raw(sig))
        subprocess.run(["openssl", "dgst", "-sha256", "-prverify", str(self.tmp / "app.pem"), "-signature", str(self.tmp / "sig")],
                       input=f"{head}.{body}".encode(), check=True, capture_output=True)
        self.assertNotIn("PRIVATE KEY", self.log)

    def test_the_app_confirms_his_approval_and_a_refusal(self):
        app = self.app()
        self.s.update(statuses=["Needs Sergey's decision"])
        self.approve(self.approved)
        self.assertEqual(self.act("approved", **app), 0, self.log)
        self.assertEqual(self.s["verdicts"][-1][:2], ["success", "Approved by Sergey"])
        self.act("review", verdict="changes", **app)
        self.assertEqual(self.s["verdicts"][-1][:2], ["failure", "AI review: changes requested"])

    def test_the_app_is_silent_without_its_key_or_for_another_base(self):
        self.assertEqual(self.act("review", verdict="approve"), 0, self.log)
        self.s["merged"] = False
        self.assertEqual(self.act("review", verdict="approve", BASE_REF="integration/x", **self.app()), 0, self.log)
        self.assertNotIn("verdicts", self.s)

    def test_no_success_from_the_app_after_the_base_was_changed(self):
        for event in ("base_ref_changed", "automatic_base_change_succeeded"):
            self.s.update(events=["labeled", event], verdicts=[], merged=False)
            self.act("review", verdict="approve", **self.app())
            self.assertEqual([v[0] for v in self.s["verdicts"]], ["pending", "failure"], self.log)

    def test_a_broken_app_is_named_in_the_log(self):
        self.s["app_gone"] = True
        self.assertEqual(self.act("review", verdict="approve", **self.app()), 0, self.log)
        self.assertNotIn("verdicts", self.s)
        self.assertIn("could not post factory-verdict", self.log)

    # The checks it waits for

    def test_a_check_that_never_started_stops_the_merge(self):
        self.expected.write_text("ci.yml\nspec-sync.yml   # a comment\n")
        self.assertEqual(self.act("review", verdict="approve"), 1, self.log)
        self.assertFalse(self.s["merged"], self.log)
        self.assertIn("these checks never started: spec-sync.yml", self.log)
        self.assertEqual(self.act("review"), 1)
        self.assert_back_to_author("Not ready for a decision", "never started: spec-sync.yml")

    def test_a_check_that_does_not_apply_is_not_waited_for(self):
        self.expected.write_text("ci.yml\nspec-sync.yml\n")
        self.s["gone"] = ["contents/.github/workflows/spec-sync.yml"]   # the pull request removes it, or is older than it
        self.assertEqual(self.act("review", verdict="approve"), 0, self.log)
        self.assertTrue(self.s["merged"])
        self.s.update(merged=False, gone=[])
        self.assertEqual(self.act("review", verdict="approve", BASE_REF="integration/x"), 0, self.log)
        self.assertTrue(self.s["merged"])

    def test_a_conflict_is_named_when_it_kept_the_checks_from_starting(self):
        self.expected.write_text("spec-sync.yml\n")
        self.s.update(statuses=["Needs Sergey's decision"], mergeable=False)
        self.approve(self.approved)
        self.assertEqual(self.act("approved"), 1)
        self.assert_back_to_author("Approved, but checks failed", "conflicts with main")

    def test_it_does_not_wait_for_itself(self):
        # Called from a product, its own jobs carry the name of the calling job in front.
        for own in ("review", "approved", "ai-review / review", "ai-review / approved"):
            self.s.update(merged=False, running=[own])
            self.assertEqual(self.act("review", verdict="approve"), 0, own + self.log)
            self.assertTrue(self.s["merged"], own)

    def test_it_waits_for_a_product_check_with_a_similar_name(self):
        self.s["running"] = ["design / review"]
        with self.assertRaises(subprocess.TimeoutExpired):
            self.act("review", verdict="approve", timeout=5)
        self.assertFalse(json.loads(self.state.read_text())["merged"])

    # When there is a card

    def test_card_when_checks_are_green(self):
        self.assertEqual(self.act("review"), 0, self.s)
        self.assert_card()

    def test_no_card_while_a_check_is_red(self):
        self.s["ci"] = "failure"
        self.assertEqual(self.act("review"), 1)
        self.assert_back_to_author("Not ready for a decision", "checks failed: check")

    def test_no_card_while_the_branch_conflicts(self):
        self.s["mergeable"] = False
        self.assertEqual(self.act("review"), 1)
        self.assert_back_to_author("Not ready for a decision", "conflicts with main")

    # When an approval stays valid

    def test_approval_survives_a_clean_merge_of_main(self):
        self.approve(self.approved)
        self.main_moves({"other.md": "y\n", "list.md": "Zero\n- zero\nRules\n- one\n- two\nNotes\n- three\n"})
        self.merge_main()
        self.assertEqual(self.act("review"), 0, self.s)
        self.assertTrue(self.s["merged"], self.log)
        self.assertIn(f"sha={self.s['head']} ", self.s["comments"][-1])

    def test_approval_survives_a_resolved_conflict_that_keeps_the_own_lines(self):
        self.approve(self.approved)
        self.main_moves({"list.md": "Rules\n- one\n- two\nNotes\n- three\n- theirs\n"})
        self.merge_main({"list.md": "Rules\n- one\n- two\nNotes\n- three\n- theirs\n- mine\n"})
        self.assertEqual(self.act("review"), 0, self.s)
        self.assertTrue(self.s["merged"], self.log)

    def test_approval_survives_two_merges_in_a_row(self):
        self.test_approval_survives_a_clean_merge_of_main()
        self.s["merged"] = False
        self.main_moves({"other.md": "z\n"})
        self.merge_main()
        self.assertEqual(self.act("review"), 0, self.s)
        self.assertTrue(self.s["merged"], self.log)

    def merge_with_pictures(self, old, new):
        self.approve(self.approved)
        self.pictures(self.approved, **old)
        self.main_moves({"other.md": "y\n"})
        self.merge_main()
        self.pictures(self.s["head"], **new)
        self.act("review", SCREENS_CHANGED="1")

    def test_approval_survives_when_the_pictures_are_the_same(self):
        shots = {"home_before": "a", "home_after": "b", "home_pair": "ab"}
        self.merge_with_pictures(shots, {**shots, "home_pair": "drawn again"})
        self.assertTrue(self.s["merged"], self.log)

    def test_new_card_when_main_changed_the_same_screen(self):
        self.merge_with_pictures({"home_before": "a", "home_after": "b"}, {"home_before": "a2", "home_after": "b2"})
        self.assert_card()

    def test_new_card_when_another_screen_now_looks_different(self):
        self.merge_with_pictures({"home_before": "a", "home_after": "b"},
                                 {"home_before": "a", "home_after": "b", "list_before": "c", "list_after": "d"})
        self.assert_card()

    def test_new_card_when_the_approved_pictures_are_not_found(self):
        self.approve(self.approved)
        self.main_moves({"other.md": "y\n"})
        self.merge_main()
        self.pictures(self.s["head"], home_before="a", home_after="b")
        self.act("review", SCREENS_CHANGED="1")
        self.assert_card()

    def test_new_card_when_the_merge_changes_an_own_line(self):
        self.approve(self.approved)
        self.main_moves({"other.md": "y\n"})
        self.merge_main()
        self.s["head"] = self.commit({"list.md": "Rules\n- one\n- two\nNotes\n- three\n- mine, but different\n"})
        self.act("review")
        self.assert_card()

    def test_new_card_when_the_merge_moves_an_own_line_elsewhere(self):
        self.approve(self.approved)
        self.main_moves({"other.md": "y\n"})
        self.merge_main()
        self.s["head"] = self.commit({"list.md": "Rules\n- one\n- two\n- mine\nNotes\n- three\n"})
        self.act("review")
        self.assert_card()

    def test_new_card_when_the_merge_undoes_something_in_main(self):
        self.approve(self.approved)
        self.main_moves({"other.md": "important fix\n"})
        self.merge_main()
        self.s["head"] = self.commit({"other.md": "x\n"})
        self.act("review")
        self.assert_card()

    def test_new_card_when_a_file_only_becomes_executable(self):
        self.approve(self.approved)
        (self.repo / "other.md").chmod(0o755)
        self.s["head"] = self.commit({})
        self.act("review")
        self.assert_card()

    def test_forged_approval_is_not_carried_over(self):
        self.approve(self.approved, key="guess")
        self.main_moves({"other.md": "y\n"})
        self.merge_main()
        self.act("review")
        self.assert_card()

    def test_approval_is_void_after_he_sent_the_pr_back(self):
        self.approve(self.approved)
        self.s["comments"].append("↩️ **Sent back by Sergey:**\n\nno")
        self.main_moves({"other.md": "y\n"})
        self.merge_main()
        self.act("review")
        self.assert_card()

    def test_an_old_approval_posted_again_by_another_account_does_not_count(self):
        self.approve(self.approved)
        copied = self.s["comments"][-1]
        self.s["comments"].append("↩️ **Sent back by Sergey:**\n\nno")
        self.s.setdefault("outsider", []).append(len(self.s["comments"]))
        self.s["comments"].append(copied)
        self.main_moves({"other.md": "y\n"})
        self.merge_main()
        self.act("review")
        self.assert_card()

    def test_a_send_back_from_another_account_does_not_void_the_approval(self):
        self.approve(self.approved)
        self.s.setdefault("outsider", []).append(len(self.s["comments"]))
        self.s["comments"].append("↩️ **Sent back by Sergey:**\n\nno")
        self.main_moves({"other.md": "y\n"})
        self.merge_main()
        self.act("review")
        self.assertEqual(self.s["merged"], True, self.log)

    def test_approval_does_not_beat_new_findings(self):
        self.approve(self.approved)
        self.main_moves({"other.md": "y\n"})
        self.merge_main()
        self.act("review", verdict="changes")
        self.assertFalse(self.s["merged"])
        self.act("review", verdict="changes", ROUNDS="3")   # a dispute after the round limit is a new question
        self.assert_card()

    # After Approve

    def press(self):
        self.s.update(statuses=["Needs Sergey's decision"], labels=["decision:approved", "needs-decision"])
        self.approve(self.s["head"])
        return self.act("approved")

    def test_approve_merges(self):
        self.assertEqual(self.press(), 0, self.s)
        self.assertTrue(self.s["merged"], self.log)
        self.assertEqual(self.s["labels"], ["decision:approved"])

    def test_short_merge_hiccup_is_retried_without_him(self):
        self.s["merge_errors"] = ["Base branch was modified (HTTP 405)"]
        self.assertEqual(self.press(), 0, self.s)
        self.assertTrue(self.s["merged"], self.log)

    def test_conflict_after_approve_goes_to_the_author(self):
        self.s["mergeable"] = False
        self.assertEqual(self.press(), 1)
        self.assert_back_to_author("Approved, merge failed", "conflicts with main")

    def test_red_check_after_approve_goes_to_the_author_and_a_rerun_merges(self):
        self.s["ci"] = "failure"
        self.assertEqual(self.press(), 1)
        self.assert_back_to_author("Approved, but checks failed", "checks failed: check")
        self.s["ci"] = "success"
        self.assertEqual(self.act("approved"), 0, self.s)
        self.assertTrue(self.s["merged"], self.log)

    def test_approve_without_a_valid_signature_is_refused(self):
        self.s.update(statuses=["Needs Sergey's decision"], labels=["decision:approved", "needs-decision"])
        self.approve(self.approved, key="guess")
        self.assertEqual(self.act("approved"), 1)
        self.assertFalse(self.s["merged"])

    def test_approve_pressed_during_the_review_counts(self):
        self.approve(self.approved)
        self.assertEqual(self.act("approved"), 0)
        self.assertFalse(self.s["merged"])
        self.assertEqual(self.act("review"), 0, self.s)
        self.assertTrue(self.s["merged"], self.log)

    def test_approval_kept_by_the_review_merges_when_github_returns_an_older_status(self):
        # gym-tracker#144: the review handed over to "approved", read "AI review in progress" back
        # and stopped, waiting for itself.
        self.approve(self.approved)
        self.s["stale"] = ["AI review in progress", "AI review in progress"]
        self.assertEqual(self.act("review"), 0, self.s)
        self.assertTrue(self.s["merged"], self.log)
        self.assertEqual(self.s["statuses"][-1], "Approved by Sergey")

    def test_a_stale_status_does_not_let_an_unsigned_approval_through(self):
        self.s.update(statuses=["Needs Sergey's decision"], labels=["decision:approved", "needs-decision"])
        self.approve(self.approved, key="guess")
        self.assertEqual(self.act("approved", FROM_REVIEW="1"), 1)
        self.assertFalse(self.s["merged"])

    def test_an_outdated_run_leaves_the_newer_commit_alone(self):
        self.s["ci"] = "failure"
        self.s["head"] = "f" * 40
        self.act("review", HEAD_SHA=self.approved)
        self.assertEqual((self.s["labels"], self.s["comments"]), ([], []))


if __name__ == "__main__":
    unittest.main()
