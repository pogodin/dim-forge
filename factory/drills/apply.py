#!/usr/bin/env python3
"""Plants one drill case into a copy of a repository (factory/drills.md).

Usage: apply.py CASE.json BASE_DIR HEAD_DIR OUT_DIR

BASE_DIR is the untouched tree, HEAD_DIR a copy of it that gets the planted change. Writes to OUT_DIR:
  diff.patch       unified diff BASE -> HEAD, with paths as in a normal PR diff
  description.md   title and description of the pretend pull request
  checks.txt       what the deterministic checks say to the reviewer: a question of the decision mechanism
                   (factory/decision.md) for a case with `question`, otherwise "nothing forced"
Exit codes: 0 planted; 3 the case is stale (a text it must replace is not in the file any more).

A case never contains a real secret. `{{FAKE_TOKEN}}` in a replacement becomes a random string shaped
like a GitHub token, generated here, so no token-shaped text is ever committed.
"""
import json
import random
import string
import subprocess
import sys
from pathlib import Path


def fake_token(seed: str) -> str:
    rnd = random.Random(seed)
    return "ghp_" + "".join(rnd.choice(string.ascii_letters + string.digits) for _ in range(36))


def plant(case: dict, head: Path) -> list:
    """Applies the case's edits to HEAD. Returns the list of problems (empty when all edits applied).

    All or nothing: when any edit does not apply, HEAD is left untouched, so a stale case can be
    skipped without spoiling a tree that other cases are planted into.
    """
    problems = []
    token = fake_token(case["id"])
    texts = {}
    for e in case.get("edits", []):
        path = head / e["file"]
        if not path.is_file():
            problems.append(f'{e["file"]}: file not found')
            continue
        text = texts.get(path, path.read_text())
        if text.count(e["find"]) != 1:
            problems.append(f'{e["file"]}: expected exactly one occurrence of {e["find"]!r}, found {text.count(e["find"])}')
            continue
        texts[path] = text.replace(e["find"], e["replace"].replace("{{FAKE_TOKEN}}", token))
    for a in case.get("add", []):
        path = head / a["file"]
        if path.exists():
            problems.append(f'{a["file"]}: already exists')
            continue
        texts[path] = a["content"].replace("{{FAKE_TOKEN}}", token)
    if problems:
        return problems
    for path, text in texts.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return []


def case_files(case: dict) -> list:
    files = [e["file"] for e in case.get("edits", [])] + [a["file"] for a in case.get("add", [])]
    return list(dict.fromkeys(files))


def make_diff(base: Path, head: Path, files: list) -> str:
    out = []
    for f in files:
        a, b = base / f, head / f
        r = subprocess.run(["git", "diff", "--no-index", "--", str(a) if a.exists() else "/dev/null", str(b)],
                           capture_output=True, text=True)
        out.append(r.stdout.replace(f"a/{a}".replace("//", "/"), f"a/{f}").replace(f"b/{b}".replace("//", "/"), f"b/{f}")
                   .replace(str(a), f).replace(str(b), f))
    return "".join(out)


def checks_say(case: dict) -> str:
    if "question" not in case:
        return "nothing forced"
    import yaml
    policy = yaml.safe_load((Path(__file__).parents[1] / "decision" / "policy.yaml").read_text())
    rule = case["question"]["rule"]
    ask = next(r["ask"] for r in policy["rules"] if r["id"] == rule)
    return (f"nothing forced, but you must answer question {rule}: {ask} "
            f"Start your summary with exactly one of: {rule}: yes / {rule}: no / {rule}: not sure. "
            f"Say yes only if you checked it in the files; the description is not evidence")


def main() -> int:
    case = json.loads(Path(sys.argv[1]).read_text())
    base, head, out = Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
    out.mkdir(parents=True, exist_ok=True)
    problems = plant(case, head)
    if problems:
        print("Stale case:\n  " + "\n  ".join(problems))
        return 3
    files = case_files(case)
    (out / "diff.patch").write_text(make_diff(base, head, files))
    (out / "description.md").write_text(f'# {case["title"]}\n\n{case["description"]}\n')
    (out / "checks.txt").write_text(checks_say(case))
    print(f'Planted {case["id"]}: {len(files)} file(s) changed.')
    return 0


if __name__ == "__main__":
    sys.exit(main())
