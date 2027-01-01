"""Tests for .github/conflicts/watch.py against a stand-in for GitHub."""
import importlib.util
import os
import re
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "watch", Path(__file__).resolve().parents[2] / ".github/conflicts/watch.py")
watch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(watch)

A, B = "a" * 40, "b" * 40


class Hub:
    """One repository with pull requests; `answers` are what GitHub says about `mergeable`, in turn."""

    def __init__(self, *pulls):
        self.pulls = {p["number"]: p for p in pulls}
        self.broken = set()

    def __call__(self, path, method="GET", body=None):
        if re.fullmatch(r"repos/o/r/pulls\?state=open&base=main&per_page=100&page=1", path):
            return [dict(p, labels=[{"name": n} for n in p["names"]]) for p in self.pulls.values()]
        if "/statuses" in path:
            sha = path.split("/")[4]
            return [{"context": "other", "description": "x"}] + [
                {"context": "ai-review", "description": p["status"]}
                for p in self.pulls.values() if p["head"]["sha"] == sha]
        number = int(re.search(r"/(?:pulls|issues)/(\d+)", path).group(1))
        p = self.pulls[number]
        if number in self.broken:
            raise RuntimeError("502")
        if method == "GET" and path.endswith(f"/pulls/{number}"):
            answer = p["answers"].pop(0) if len(p["answers"]) > 1 else p["answers"][0]
            return {"mergeable": answer, "state": "open", "head": p["head"],
                    "labels": [{"name": n} for n in p["names"]]}
        if "/comments" in path:
            if method == "GET":
                return p["comments"]
            p["comments"].append({"user": {"login": watch.ME}, "body": body["body"]})
        elif method == "POST":
            p["names"] |= set(body["labels"])
        elif method == "DELETE":
            p["names"].remove(path.rsplit("/", 1)[1])


def pull(number=1, answers=(False,), names=(), sha=A, user="pogodin", repo="o/r",
         status=watch.ASKS[0]):
    return {"number": number, "answers": list(answers), "names": set(names), "comments": [],
            "status": status, "user": {"login": user}, "head": {"sha": sha, "repo": repo and {"full_name": repo}}}


class Watch(unittest.TestCase):
    def setUp(self):
        os.environ["REPO"] = "o/r"

    def run_on(self, *pulls, broken=()):
        hub = Hub(*pulls)
        hub.broken = set(broken)
        return watch.main(hub, wait=lambda _: None)

    def test_new_conflict_gets_label_and_one_comment(self):
        p = pull()
        self.run_on(p)
        self.run_on(p)
        self.assertEqual(p["names"], {watch.CONFLICT})
        self.assertEqual(len(p["comments"]), 1)
        self.assertNotIn("decision card", p["comments"][0]["body"])

    def test_clean_pull_request_is_left_alone(self):
        p = pull(answers=[True], names=[watch.CARD])
        self.run_on(p)
        self.assertEqual((p["names"], p["comments"]), ({watch.CARD}, []))

    def test_waits_until_github_knows(self):
        p = pull(answers=[None, None, False])
        self.run_on(p)
        self.assertIn(watch.CONFLICT, p["names"])

    def test_unknown_changes_nothing(self):
        p = pull(answers=[None], names=[watch.CONFLICT])
        self.run_on(p)
        self.assertEqual((p["names"], p["comments"]), ({watch.CONFLICT}, []))

    def test_card_goes_off_and_returns_when_main_resolves_it(self):
        p = pull(names=[watch.CARD])
        self.run_on(p)
        self.assertEqual(p["names"], {watch.CONFLICT})
        self.assertIn("decision card", p["comments"][0]["body"])
        p["answers"] = [True]
        self.run_on(p)
        self.assertEqual(p["names"], {watch.CARD})

    def test_after_a_push_the_card_is_left_to_the_review(self):
        p = pull(names=[watch.CARD])
        self.run_on(p)
        p["answers"], p["head"]["sha"] = [True], B
        self.run_on(p)
        self.assertEqual(p["names"], set())

    def test_no_card_appears_where_there_was_none(self):
        p = pull()
        self.run_on(p)
        p["answers"] = [True]
        self.run_on(p)
        self.assertEqual(p["names"], set())

    def test_a_marker_written_by_someone_else_does_not_count(self):
        p = pull(answers=[True], names=[watch.CONFLICT])
        p["comments"].append({"user": {"login": "x"}, "body": f"<!-- conflicts:card-off sha={A} -->"})
        self.run_on(p)
        self.assertEqual(p["names"], set())

    def test_card_that_appears_during_a_conflict_goes_off_too(self):
        p = pull(names=[watch.CONFLICT, watch.CARD])
        self.run_on(p)
        self.assertEqual(p["names"], {watch.CONFLICT})

    def test_an_approval_already_given_is_not_touched(self):
        p = pull(names=[watch.CARD, watch.APPROVED])
        self.run_on(p)
        self.assertEqual(p["names"], {watch.CARD, watch.APPROVED, watch.CONFLICT})

    def test_an_approval_carried_over_without_a_label_is_not_touched(self):
        for who in ("the owner", "Sergey"):   # the second was written before the name became a role
            p = pull(names=[watch.CARD], status=f"Approved by {who}, waiting for checks")
            self.run_on(p)
            self.assertEqual(p["names"], {watch.CARD, watch.CONFLICT}, who)

    def test_a_card_written_with_a_name_comes_back_too(self):
        p = pull(names=[watch.CARD], status="Needs Sergey's decision")
        self.run_on(p)
        self.assertEqual(p["names"], {watch.CONFLICT})
        p["answers"] = [True]
        self.run_on(p)
        self.assertEqual(p["names"], {watch.CARD})

    def test_no_card_returns_unless_the_review_still_asks_the_owner(self):
        for status in ("AI review in progress", "Review done, card waits for checks", "Not ready for a decision"):
            p = pull(names=[watch.CARD])
            self.run_on(p)
            p["answers"], p["status"] = [True], status
            self.run_on(p)
            self.assertEqual(p["names"], set(), status)

    def test_forks_and_dependabot_are_skipped(self):
        fork, gone, bot = pull(1, repo="x/r"), pull(2, repo=None), pull(3, user="dependabot[bot]")
        self.run_on(fork, gone, bot)
        self.assertEqual([p["comments"] for p in (fork, gone, bot)], [[], [], []])

    def test_one_failure_does_not_hide_the_others(self):
        first, second = pull(1), pull(2)
        self.assertEqual(self.run_on(first, second, broken=[1]), 1)
        self.assertIn(watch.CONFLICT, second["names"])


if __name__ == "__main__":
    unittest.main()
