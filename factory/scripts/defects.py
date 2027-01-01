#!/usr/bin/env python3
"""The defect ledger (factory/problems.md): every fix of a defect names its `problem` issue, and the issue says where the
defect came from and who found it. This is how we know whether the checks work.

  defects.py check    PR_BODY and REPO in the environment; fails unless the description has one of these lines:
                        Fixes problem #N            (or owner/repo#N; the issue must hold the four fields)
                        Not a defect: <reason>
  defects.py count    issues as a JSON list on stdin -> {"by finder": n, ...} on stdout, for the weekly review
"""
import json
import os
import re
import subprocess
import sys
from collections import Counter

FIXES = re.compile(r"^[ \t]*Fixes problem ([\w.-]+/[\w.-]+)?#(\d+)\b", re.I | re.M)
WAIVER = re.compile(r"^[ \t]*Not a defect:[ \t]*(\S.{9,})$", re.I | re.M)
FINDERS = ("owner", "user", "agent", "test", "nightly", "keeper", "audit", "reviewer", "drill")
OLD_FINDERS = {"sergey": "owner"}   # written in issues before the name became a role
LEVELS = ("unit", "integration", "flow", "device", "release", "workflow", "review", "spec")
# field -> the words its value may start with (None: any text)
FIELDS = {"Introduced in": None, "Found by": FINDERS, "Lived": None, "Should have been caught by": LEVELS}


def visible(text):
    return re.sub(r"<!--.*?-->", "", text or "", flags=re.S).replace("\r", "")


def field(body, name):
    m = re.search(rf"^[ \t>*-]*{re.escape(name)}\**:\**[ \t]*(?!\*)(\S.*)$", visible(body), re.I | re.M)
    return m.group(1).strip(" *") if m else None


def first_word(value):
    m = re.match(r"[a-z]+", (value or "").lower())
    word = m.group(0) if m else ""
    return OLD_FINDERS.get(word, word)


def faults(issue):
    """What is wrong with a problem issue, as sentences; empty when it is complete."""
    out = []
    if "pull_request" in issue:
        return ["it is a pull request, not an issue"]
    if "problem" not in [l["name"] for l in issue.get("labels", [])]:
        out.append("it has no label `problem`")
    for name, words in FIELDS.items():
        value = field(issue.get("body"), name)
        if not value:
            out.append(f"the line `{name}: ...` is missing")
        elif words and first_word(value) not in words:
            out.append(f"`{name}:` must start with one of: {', '.join(words)}")
    return out


def read_issue(repo, number):
    done = subprocess.run(["gh", "api", f"repos/{repo}/issues/{number}"], capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(f"::error::Could not read {repo}#{number}: {done.stderr.strip()[:200]}")
    return json.loads(done.stdout)


def check(body, repo, read=read_issue):
    """Messages for the log; the check fails when there is any."""
    text = visible(body)
    fixes = {(r or repo, n) for r, n in FIXES.findall(text)}
    if not fixes:
        if WAIVER.search(text):
            return []
        return ["The description must say whether this fixes a defect. Add a line `Fixes problem #N` (an issue labelled "
                "`problem`) or `Not a defect: <reason>`. How: https://github.com/pogodin/dim-forge/blob/main/factory/problems.md"]
    return [f"{r}#{n}: {fault}. Complete the issue, then re-run this check."
            for r, n in sorted(fixes) for fault in faults(read(r, n))]


def count(issues):
    found = (first_word(field(i.get("body"), "Found by")) for i in issues)
    return dict(sorted(Counter(f if f in FINDERS else "not recorded" for f in found).items()))


def main():
    if sys.argv[1:] == ["count"]:
        print(json.dumps(count(json.load(sys.stdin))))
        return 0
    if sys.argv[1:] != ["check"]:
        sys.exit(__doc__)
    wrong = check(os.environ.get("PR_BODY", ""), os.environ["REPO"])
    for line in wrong:
        print(f"::error::{line}")
    if not wrong:
        print("The defect ledger is in order.")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
