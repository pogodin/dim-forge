"""GitHub refuses a label description over 100 characters, and sync-labels.sh stops there."""
import json
import os
import pathlib
import re
import subprocess
import tempfile
import unittest

LABELS = pathlib.Path(__file__).resolve().parents[1] / "labels.yaml"


class Labels(unittest.TestCase):
    def test_descriptions_fit_github(self):
        found = re.findall(r'name: "([^"]+)".*description: "([^"]*)"', LABELS.read_text())
        self.assertGreater(len(found), 10)
        self.assertEqual([name for name, text in found if len(text) > 100], [])

    def test_a_label_gets_its_new_name_and_keeps_its_issues(self):
        for both in (False, True):   # True: an agent has already used the new name
            issues = {"1": ["status:needs-sergey"], "2": ["status:needs-sergey", "scout"]}
            left, labels = sync(issues, ["status:needs-sergey"] + (["status:needs-owner"] if both else []))
            self.assertEqual({n: sorted(v) for n, v in left.items()}, {"1": ["status:needs-owner"], "2": ["scout", "status:needs-owner"]}, both)
            self.assertNotIn("status:needs-sergey", labels)


GH = """#!/usr/bin/env python3
import json, os, sys, urllib.parse
args = sys.argv[2:]
method = args[args.index("-X") + 1] if "-X" in args else "GET"
path = urllib.parse.unquote(next(a for a in args if a.startswith("repos/"))).split("/", 3)[3]
given = dict(args[i + 1].split("=", 1) for i, a in enumerate(args) if a == "-f")
state = json.load(open(os.environ["STATE"]))
labels, issues = state["labels"], state["issues"]
if path.startswith("issues?"):
    label = path.split("labels=")[1].split("&")[0]
    print(next((n for n, names in issues.items() if label in names), ""))
elif path.startswith("issues/"):
    number, _, label = path[len("issues/"):].partition("/labels")
    if method == "POST": issues[number].append(given["labels[]"])
    else: issues[number].remove(label[1:])
elif path == "labels": labels.append(given["name"])
else:
    name = path[len("labels/"):]
    if name not in labels: sys.exit(1)
    if "new_name" in given:
        labels[labels.index(name)] = given["new_name"]
        for names in issues.values():
            names[:] = [given["new_name"] if x == name else x for x in names]
    elif method == "DELETE": labels.remove(name)
json.dump(state, open(os.environ["STATE"], "w"))
"""


def sync(issues, labels):
    """Runs sync-labels.sh against a pretended GitHub; gives back its issues and labels."""
    with tempfile.TemporaryDirectory() as tmp:
        gh, state = pathlib.Path(tmp, "gh"), pathlib.Path(tmp, "state")
        gh.write_text(GH)
        gh.chmod(0o755)
        state.write_text(json.dumps({"issues": issues, "labels": labels}))
        subprocess.run(["bash", str(LABELS.parent / "scripts" / "sync-labels.sh"), "o/r"], check=True, capture_output=True,
                       env={**os.environ, "PATH": f"{tmp}:{os.environ['PATH']}", "STATE": str(state)})
        after = json.loads(state.read_text())
    return after["issues"], after["labels"]


if __name__ == "__main__":
    unittest.main()
