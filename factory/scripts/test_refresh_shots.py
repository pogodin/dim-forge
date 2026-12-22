"""Tests for .github/ai-review/refresh_shots.py: whose pictures are taken again after a merge into main.

Run: python3 -m unittest discover -s factory/scripts -p 'test_*.py'
"""
import base64
import importlib.util
import json
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / ".github/ai-review/refresh_shots.py"
spec = importlib.util.spec_from_file_location("refresh_shots", SCRIPT)
shots = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shots)


def pull(number, repo="o/r", merged=None):
    return {"number": number, "head": {"sha": f"sha{number}", "repo": repo and {"full_name": repo}}, "base": {"ref": "main"}, "merged_at": merged}


class FakeGitHub:
    """`pictures`: pull request number -> names of its changed screens. No entry = no pictures."""

    def __init__(self, pictures, open_pulls, running=0, conflicts=()):
        self.pictures, self.open, self.running, self.conflicts = pictures, open_pulls, running, conflicts
        self.updated, self.comments = [], []

    def __call__(self, path, method="GET", **fields):
        path = path.removeprefix("repos/o/r/")
        if path == "commits/merged/pulls":
            return [pull(1, merged="2026-12-22")]
        if path.startswith("pulls?"):
            return self.open
        if path.startswith("actions/runs"):
            self.running -= 1
            return {"workflow_runs": [{"name": "ui-shots", "status": "in_progress" if self.running >= 0 else "completed"}]}
        if path.startswith("contents/"):
            number = int(path.split("/")[1].removeprefix("pr-"))
            if number not in self.pictures or self.running > 0:
                raise shots.Refused("gh: Not Found (HTTP 404)")
            manifest = {"screens": [{"name": n} for n in self.pictures[number]]}
            return {"content": base64.b64encode(json.dumps(manifest).encode()).decode()}
        number = int(path.split("/")[1])
        if path.endswith("/update-branch"):
            if number in self.conflicts:
                raise shots.Refused("gh: merge conflict between base and head (HTTP 422)")
            self.updated.append((number, fields["expected_head_sha"]))
        elif path.endswith("/comments"):
            self.comments.append((number, fields["body"]))


class Refresh(unittest.TestCase):
    def run_on(self, github):
        shots.refresh(github, "o/r", "merged", wait=lambda _: None)
        return [number for number, _ in github.updated]

    def test_only_pull_requests_with_the_same_screen(self):
        github = FakeGitHub({1: ["workout"], 2: ["workout", "history"], 3: ["history"]}, [pull(2), pull(3), pull(4)])
        self.assertEqual(self.run_on(github), [2])
        self.assertEqual(github.updated, [(2, "sha2")])   # refused by GitHub if somebody pushed meanwhile
        self.assertIn("#1 changed the same screens (`workout`)", github.comments[0][1])

    def test_dark_and_light_are_one_screen(self):
        self.assertEqual(self.run_on(FakeGitHub({1: ["workout"], 2: ["workout-dark"]}, [pull(2)])), [2])

    def test_nothing_when_the_merge_changed_no_screen(self):
        self.assertEqual(self.run_on(FakeGitHub({2: ["workout"]}, [pull(2)])), [])
        self.assertEqual(self.run_on(FakeGitHub({1: [], 2: ["workout"]}, [pull(2)])), [])

    def test_waits_for_pictures_that_are_being_taken(self):
        github = FakeGitHub({1: ["workout"], 2: ["workout"]}, [pull(2)])
        merged = shots.changed_screens(github, "o/r", 1, "sha1")
        self.assertEqual(merged, {"workout"})
        waited = []
        github.running = 0
        original = github.__call__

        def slow(path, method="GET", **fields):
            if path.endswith("pulls?state=open&base=main&per_page=100"):
                github.running = 3
            return original(path, method, **fields)
        shots.refresh(slow, "o/r", "merged", wait=waited.append)
        self.assertEqual((len(waited), github.updated), (3, [(2, "sha2")]))

    def test_a_conflict_is_left_to_the_author_and_does_not_stop_the_rest(self):
        github = FakeGitHub({1: ["workout"], 2: ["workout"], 3: ["workout"]}, [pull(2), pull(3)], conflicts=[2])
        self.assertEqual(self.run_on(github), [3])
        self.assertEqual([n for n, _ in github.comments], [3])

    def test_forks_are_left_alone(self):
        github = FakeGitHub({1: ["workout"], 2: ["workout"], 3: ["workout"]}, [pull(2, repo="x/r"), pull(3, repo=None)])
        self.assertEqual(self.run_on(github), [])

    def test_other_errors_are_not_taken_for_missing_pictures(self):
        def broken(path, method="GET", **fields):
            raise shots.Refused("gh: Server Error (HTTP 502)")
        with self.assertRaises(shots.Refused):
            shots.changed_screens(broken, "o/r", 1, "sha1")


if __name__ == "__main__":
    unittest.main()
