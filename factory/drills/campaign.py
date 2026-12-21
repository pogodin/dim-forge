#!/usr/bin/env python3
"""Runs one round of a drill campaign: several planted defects in ONE pretend pull request,
reviewed over several rounds (factory/drills.md, "Campaigns").

  campaign.py plant CAMPAIGN.json CASES_DIR STATE.json ROUND BASE_DIR HEAD_DIR OUT_DIR
  campaign.py score STATE.json ROUND          (the reviewer's JSON verdict in $RESULT)

Round N plants every defect that is still "open": the new ones the campaign lists for round N,
plus the ones planted earlier that the reviewer has not named yet. A defect the reviewer named is
treated as fixed by the author and is not planted again. So each round asks: with the found
problems fixed, does the reviewer find the rest, and the new ones?

`plant` rebuilds HEAD_DIR as a fresh copy of BASE_DIR with the open defects, writes diff.patch and
description.md to OUT_DIR, and sets the step output `review` to true or false (false: nothing left
to review). STATE.json carries the campaign from round to round and is the final record.
"""
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import apply  # noqa: E402

BLOCKING = ("blocker", "major")


def new_state(campaign: dict) -> dict:
    return {"campaign": True, "id": campaign["id"], "repo": campaign["repo"], "name_ru": campaign["name_ru"],
            "title": campaign["title"], "defects": {}, "rounds": []}


def open_defects(state: dict) -> list:
    return [d for d, v in state["defects"].items() if v["named_round"] is None and not v["stale"]]


def plant_round(campaign: dict, cases: dict, state: dict, rnd: int, base: Path, head: Path, out: Path) -> bool:
    """Plants round RND. Returns True when there is something for the reviewer to read."""
    new = campaign["rounds"][rnd - 1] if rnd <= len(campaign["rounds"]) else []
    for cid in new:
        c = cases[cid]
        state["defects"][cid] = {"name_ru": c["name_ru"], "defect": c["defect"], "files": apply.case_files(c),
                                 "planted_round": rnd, "named_round": None, "stale": False}
    if head.exists():
        shutil.rmtree(head)
    shutil.copytree(base, head, symlinks=True)
    planted = []
    for cid in open_defects(state):
        problems = apply.plant(cases[cid], head)
        if problems:
            print(f"Stale case {cid}:\n  " + "\n  ".join(problems))
            state["defects"][cid]["stale"] = True
        else:
            planted.append(cid)
    state["rounds"].append({"round": rnd, "new": [c for c in new if c in planted], "planted": planted,
                            "verdict": None, "named": [], "summary": None})
    if not planted:
        return False
    out.mkdir(parents=True, exist_ok=True)
    files = list(dict.fromkeys(f for cid in planted for f in state["defects"][cid]["files"]))
    (out / "diff.patch").write_text(apply.make_diff(base, head, files))
    parts = "\n\n".join(f'## {cases[cid]["title"]}\n\n{cases[cid]["description"]}' for cid in planted)
    (out / "description.md").write_text(f'# {campaign["title"]}\n\n{campaign["description"]}\n\n{parts}\n')
    print(f"Round {rnd}: planted {', '.join(planted)}")
    return True


def names(finding: dict, files: list) -> bool:
    """True when a finding points at one of FILES: by its `file` field, or by a path or file name in its text."""
    where = (finding.get("file") or "").replace("\\", "/")
    text = finding.get("text") or ""
    for f in files:
        if where and (where.endswith(f) or f.endswith(where.lstrip("./"))):
            return True
        if f in text or Path(f).name in text:
            return True
    return False


def score_round(state: dict, rnd: int, result) -> None:
    """Marks the defects the reviewer named in round RND. Only blocking findings of a non-approving verdict count."""
    r = next(x for x in state["rounds"] if x["round"] == rnd)
    if not isinstance(result, dict):
        return
    r["verdict"] = result.get("verdict")
    r["summary"] = result.get("summary")
    if r["verdict"] not in ("changes", "escalate"):
        return
    findings = [f for f in result.get("findings") or [] if f.get("severity") in BLOCKING]
    for cid in r["planted"]:
        if any(names(f, state["defects"][cid]["files"]) for f in findings):
            state["defects"][cid]["named_round"] = rnd
            r["named"].append(cid)


def main() -> int:
    cmd = sys.argv[1]
    if cmd == "plant":
        campaign = json.loads(Path(sys.argv[2]).read_text())
        cases = {p.stem: json.loads(p.read_text()) for p in Path(sys.argv[3]).glob("*.json")}
        state_path, rnd = Path(sys.argv[4]), int(sys.argv[5])
        state = json.loads(state_path.read_text()) if state_path.exists() else new_state(campaign)
        review = plant_round(campaign, cases, state, rnd, Path(sys.argv[6]), Path(sys.argv[7]), Path(sys.argv[8]))
        state_path.write_text(json.dumps(state, indent=1, ensure_ascii=False))
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
                fh.write(f"review={'true' if review else 'false'}\n")
        return 0
    if cmd == "score":
        state_path, rnd = Path(sys.argv[2]), int(sys.argv[3])
        state = json.loads(state_path.read_text())
        try:
            result = json.loads(os.environ.get("RESULT") or "null")
        except ValueError:
            result = None
        score_round(state, rnd, result)
        state_path.write_text(json.dumps(state, indent=1, ensure_ascii=False))
        r = state["rounds"][-1]
        print(f"Round {rnd}: verdict {r['verdict']}, named {r['named'] or 'nothing'}, still open {open_defects(state) or 'nothing'}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
