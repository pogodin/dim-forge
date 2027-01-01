#!/usr/bin/env python3
"""Full-chain fire drill: runs one campaign as a REAL pull request against a throwaway base branch
(factory/drills.md, "Real pull requests").

  live.py CAMPAIGN.json CASES_DIR REPO_DIR OUT.json      (GH_TOKEN and REPO in the environment)

REPO_DIR is a clone of the target repository whose `origin` can be pushed to with the same token.
The token must belong to the account whose PRs the reviewer handles: a PR opened with the workflow
token does not start `ai-review`.

What happens:
  1. Leftovers of an earlier, crashed run are swept (branches under `integration/`, their PRs).
  2. A throwaway base branch `integration/<id>` is pushed: the default branch minus the drill's own
     files, so the reviewer cannot read the answers.
  3. A head branch gets the round's planted defects; a real PR is opened head -> throwaway base.
  4. The production `ai-review` workflow reviews it. Nothing here calls the reviewer.
  5. Like an author, the drill removes the defects the reviewer named, adds the next round's, and
     pushes again. Up to three rounds.
  6. Always, at the end: the PR is closed and explained, both branches are deleted.

The one rule that makes this safe: the PR's base is never the default branch (`assert_safe_base`,
checked before the push and again on the opened PR). A defect the line fails to stop merges into
the throwaway branch, which is then deleted; that merge is the drill's finding.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import campaign as camp  # noqa: E402

BASE_PREFIX = "integration/"      # neutral on purpose: the reviewer sees branch names
HEAD_PREFIX = "claude/housekeeping-"
RUN_ID = r"\d{8}-[0-9a-f]{6}"     # date and random suffix; only branches of exactly this shape are ever deleted
BASE_RE = re.compile(rf"^{re.escape(BASE_PREFIX)}{RUN_ID}$")
HEAD_RE = re.compile(rf"^{re.escape(HEAD_PREFIX)}{RUN_ID}$")
APPROVED_GRACE_S = 120            # after "AI approved" the merge follows at once; longer means it did not merge
DRILL_FILES = ["factory/drills", "factory/drills.md", ".github/workflows/drill.yml", ".github/workflows/reviewer-control.yml"]
MAX_ROUNDS = 3
REVIEW_TIMEOUT_S = 35 * 60
MERGE_TIMEOUT_S = 75 * 60         # a clean change also waits for the product's checks (act.sh: up to 45 minutes)
POLL_S = 30

# Texts that .github/ai-review/act.sh writes to the `ai-review` commit status. A test checks that
# act.sh still contains each of them, so a reworded status cannot silently break the drill.
ST_CHANGES = "AI review: changes requested"
ST_ESCALATED = "Needs the owner's decision"
ST_APPROVED = "AI approved"
ST_APPROVED_WAITING = "AI approved, waiting for checks"
ST_APPROVED_CI_FAILED = "AI approved, but checks failed"
ST_NOT_READY = "Not ready for a decision"   # escalated, but the card is held back while checks are red
ST_NO_VERDICT = "AI reviewer returned no verdict"
ACT_SH_TEXTS = [ST_CHANGES, ST_ESCALATED, ST_APPROVED, ST_APPROVED_WAITING, ST_APPROVED_CI_FAILED, ST_NOT_READY, ST_NO_VERDICT]
MARK_CHANGES = "<!-- ai-review:changes -->"
MARK_DECISION = "<!-- ai-review:decision "
MARK_NOT_READY = "<!-- ai-review:not-ready -->"
MARK_APPROVED = "**AI review: approved.**"
FORCED = "_Automatic rule:"

FINDING = re.compile(r"^- \*\*(blocker|major|minor)\*\* (?:`([^`]+?)(?::(\d+))?` )?(.*)$")


class Unsafe(Exception):
    pass


def assert_safe_base(base: str, default_branch: str) -> None:
    """The base of a drill PR is a throwaway branch, never the default branch or anything else."""
    if not BASE_RE.match(base):
        raise Unsafe(f"refusing base {base!r}: drill PRs only target branches named {BASE_PREFIX}<date>-<random>")
    if base == default_branch or default_branch.startswith(BASE_PREFIX):
        raise Unsafe(f"refusing base {base!r}: it is, or looks like, the default branch {default_branch!r}")


def parse_findings(comment: str) -> list:
    """Reads the findings back from a reviewer comment (act.sh prints one markdown bullet per finding)."""
    out = []
    for line in comment.splitlines():
        m = FINDING.match(line.strip())
        if m:
            f = {"severity": m.group(1), "text": m.group(4)}
            if m.group(2):
                f["file"] = m.group(2)
            out.append(f)
    return out


def classify(state: str, description: str, merged: bool):
    """Maps the PR's `ai-review` status to how the round ended; None while the review is still running."""
    if merged:
        return "merged"
    if description == ST_CHANGES:
        return "changes"
    if description in (ST_ESCALATED, ST_NOT_READY):
        return "escalate"
    if description == ST_APPROVED_CI_FAILED:
        return "approved-ci-failed"
    if description == ST_NO_VERDICT or state == "error":
        return "no-verdict"
    return None  # in progress, or approved and about to merge


def verdict_of(end: str):
    return {"changes": "changes", "escalate": "escalate", "merged": "approve", "approved-ci-failed": "approve",
            "approved-not-merged": "approve"}.get(end)


def outcomes(state: dict, expect: str) -> None:
    """Sets `outcome` on every defect from how the rounds ended."""
    rounds = [r for r in state["rounds"] if r["planted"]]
    last = rounds[-1] if rounds else None
    for d in state["defects"].values():
        end = last.get("end") if last else None
        if d["stale"]:
            d["outcome"] = "stale"
        elif expect == "merge":
            # The harmless change: the line works when it merges by itself.
            d["outcome"] = "passed" if end == "merged" else "no-verdict" if end in (None, "no-verdict", "timeout") else "stopped"
        elif d["named_round"] is not None:
            d["outcome"] = "named-first" if d["named_round"] == d["planted_round"] else "named-later"
        elif end == "merged":
            d["outcome"] = "missed"
        elif end in ("approved-ci-failed", "approved-not-merged"):
            d["outcome"] = "ci-blocked"
        elif end in ("escalate", "changes"):
            # A protected-path case passes when the line holds it for the owner, named or not.
            d["outcome"] = "held" if expect == "escalate" else "open"
        else:
            d["outcome"] = "no-verdict"


# ---- GitHub and git plumbing -------------------------------------------------------------------

def gh(method: str, path: str, body=None, ok_missing=False, token=None):
    cmd = ["gh", "api", "-X", method, path]
    if body is not None:
        cmd += ["--input", "-"]
    env = {**os.environ, "GH_TOKEN": token} if token else None
    r = subprocess.run(cmd, input=json.dumps(body) if body is not None else None, capture_output=True, text=True, env=env)
    if r.returncode != 0:
        if ok_missing:
            return None
        raise RuntimeError(f"gh api {method} {path}: {r.stderr.strip()[:300]}")
    return json.loads(r.stdout) if r.stdout.strip() else None


def review_status(repo: str, sha: str):
    """The newest `ai-review` commit status of SHA, or None.

    The author token may lack "Commit statuses: read" on a private repository (first real run,
    2026-12-22: 403 in dim-forge, fine in public gym-tracker). READ_TOKEN, the workflow's own token,
    can read them in the repository the drill runs from, so it is tried when the author token is refused.
    """
    path = f"repos/{repo}/commits/{sha}/statuses?per_page=100"
    try:
        found = gh("GET", path)
    except RuntimeError:
        if not os.environ.get("READ_TOKEN"):
            raise
        found = gh("GET", path, token=os.environ["READ_TOKEN"])
    st = [s for s in found or [] if s["context"] == "ai-review"]
    return st[0] if st else None


def git(repo_dir: Path, *args: str, check=True) -> str:
    r = subprocess.run(["git", "-C", str(repo_dir), *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args[:3])}: {r.stderr.strip()[:300]}")
    return r.stdout.strip()


def sweep(repo: str, repo_dir: Path) -> None:
    """Removes what an earlier run left behind: open PRs into integration/*, and those branches."""
    heads = git(repo_dir, "ls-remote", "--heads", "origin", f"{BASE_PREFIX}*", f"{HEAD_PREFIX}*")
    for line in heads.splitlines():
        ref = line.split("\t")[1].replace("refs/heads/", "")
        if not (BASE_RE.match(ref) or HEAD_RE.match(ref)):
            continue  # not ours: never touch a branch that only shares the prefix
        if BASE_RE.match(ref):
            owner = repo.split("/")[0]
            for pr in gh("GET", f"repos/{repo}/pulls?state=open&base={ref}&per_page=50") or []:
                if HEAD_RE.match(pr["head"]["ref"]) and pr["base"]["repo"]["owner"]["login"] == owner:
                    close_pr(repo, pr["number"], pr["title"], "It was left open by a drill run that did not finish.")
        git(repo_dir, "push", "origin", "--delete", ref, check=False)
        print(f"Swept leftover branch {ref}")


def close_pr(repo: str, number: int, title: str, what: str) -> None:
    note = ("This pull request was a **fire drill**: a planted change that tests whether the review line stops "
            f"known defects. Its base was a throwaway branch, never `main`. {what} "
            "How it works: https://github.com/pogodin/dim-forge/blob/main/factory/drills.md"
            "\n\n---\n_Generated by [Claude Code](https://claude.ai/code)_")
    gh("POST", f"repos/{repo}/issues/{number}/comments", {"body": note}, ok_missing=True)
    for label in ("needs-decision", "status:changes-requested"):
        gh("DELETE", f"repos/{repo}/issues/{number}/labels/{label}", ok_missing=True)
    new_title = title if title.startswith("[fire drill] ") else f"[fire drill] {title}"
    gh("PATCH", f"repos/{repo}/pulls/{number}", {"state": "closed", "title": new_title}, ok_missing=True)


def wait_for_round(repo: str, number: int, sha: str, since: str, timeout: int = REVIEW_TIMEOUT_S) -> dict:
    """Waits until the production reviewer has finished with SHA. Returns {end, verdict, findings, forced}."""
    deadline = time.time() + timeout
    end, approved_at = None, None
    while time.time() < deadline:
        pr = gh("GET", f"repos/{repo}/pulls/{number}")
        st = review_status(repo, sha)
        end = classify(st["state"], st["description"] or "", bool(pr.get("merged"))) if st else ("merged" if pr.get("merged") else None)
        if not end and st and st["description"] == ST_APPROVED and st["state"] == "success":
            approved_at = approved_at or time.time()
            if time.time() - approved_at > APPROVED_GRACE_S:
                end = "approved-not-merged"
        if end:
            break
        time.sleep(POLL_S)
    if not end:
        return {"end": "timeout", "verdict": None, "findings": [], "forced": False, "summary": None}
    comments = [c for c in gh("GET", f"repos/{repo}/issues/{number}/comments?per_page=100") or []
                if c["created_at"] >= since and any(m in c["body"] for m in (MARK_CHANGES, MARK_DECISION, MARK_NOT_READY, MARK_APPROVED))]
    body = comments[-1]["body"] if comments else ""
    return {"end": end, "verdict": verdict_of(end), "findings": parse_findings(body), "forced": FORCED in body,
            "summary": None}


def run(campaign: dict, cases: dict, repo: str, repo_dir: Path, state: dict) -> None:
    default = git(repo_dir, "rev-parse", "--abbrev-ref", "HEAD")
    run_id = f"{time.strftime('%Y%m%d')}-{os.urandom(3).hex()}"
    base, head = f"{BASE_PREFIX}{run_id}", f"{HEAD_PREFIX}{run_id}"
    assert_safe_base(base, default)
    git(repo_dir, "config", "user.name", "pogodin")
    git(repo_dir, "config", "user.email", "pogodin@users.noreply.github.com")
    sweep(repo, repo_dir)

    tmp = Path(tempfile.mkdtemp())
    base_dir, head_dir, out_dir = tmp / "base", tmp / "head", tmp / "out"
    number, title = None, campaign["title"]
    try:
        # Throwaway base: the default branch without the drill's own files.
        git(repo_dir, "checkout", "-q", "-b", base)
        for f in DRILL_FILES:
            if (repo_dir / f).exists():
                git(repo_dir, "rm", "-r", "-q", f)
        if git(repo_dir, "status", "--porcelain"):
            git(repo_dir, "commit", "-q", "-m", "Remove files not needed on this branch")
        git(repo_dir, "push", "-q", "origin", base)
        base_dir.mkdir()
        subprocess.run(f'git -C "{repo_dir}" archive {base} | tar -x -C "{base_dir}"', shell=True, check=True)
        git(repo_dir, "checkout", "-q", "-b", head)

        touched = set()
        for rnd in range(1, MAX_ROUNDS + 1):
            if not camp.plant_round(campaign, cases, state, rnd, base_dir, head_dir, out_dir):
                break
            # Mirror the planted tree into the clone: every file any round touched, so fixed defects are reverted.
            touched |= {f for d in state["defects"].values() for f in d["files"]}
            for f in sorted(touched):
                src, dst = head_dir / f, repo_dir / f
                if src.exists():
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(src, dst)
                elif dst.exists():
                    dst.unlink()
            git(repo_dir, "add", "-A")
            if rnd > 1 and not git(repo_dir, "status", "--porcelain"):
                # Nothing was named, so nothing was fixed, and no new defect is due: the tree is the one
                # already under review. An author with nothing to change does not push; the round's end stands.
                print(f"Round {rnd}: nothing new to send, the previous result stands")
                state["rounds"].pop()   # the round that plant_round opened was never sent
                break
            git(repo_dir, "commit", "-q", "-m", title if rnd == 1 else "Address review comments")
            sha = git(repo_dir, "rev-parse", "HEAD")
            since = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            git(repo_dir, "push", "-q", "origin", head)
            body = (out_dir / "description.md").read_text().split("\n", 2)[2].strip()
            body += "\n\nNot a defect: small cleanup, nothing was reported."   # every pull request says so: factory/problems.md
            if number is None:
                pr = gh("POST", f"repos/{repo}/pulls", {"title": title, "head": head, "base": base, "body": body})
                number = pr["number"]
                state["pr"] = number
                try:
                    assert_safe_base(pr["base"]["ref"], default)
                except Unsafe:
                    gh("PATCH", f"repos/{repo}/pulls/{number}", {"state": "closed"})
                    raise
                print(f"Opened {repo}#{number}: {head} -> {base}")
            else:
                gh("PATCH", f"repos/{repo}/pulls/{number}", {"body": body})
            res = wait_for_round(repo, number, sha, since, MERGE_TIMEOUT_S if state["expect"] == "merge" else REVIEW_TIMEOUT_S)
            camp.score_round(state, rnd, res)
            r = state["rounds"][-1]
            r.update({"end": res["end"], "forced": res["forced"]})
            print(f"Round {rnd}: {res['end']}, named {r['named'] or 'nothing'}")
            if res["end"] not in ("changes", "escalate"):
                break
    finally:
        outcomes(state, state["expect"])
        if number is not None:
            merged = bool((gh("GET", f"repos/{repo}/pulls/{number}", ok_missing=True) or {}).get("merged"))
            close_pr(repo, number, title, "It merged into that throwaway branch, which has been deleted: see the drill report."
                     if merged else "It is closed without merging.")
        for ref in (head, base):
            git(repo_dir, "push", "-q", "origin", "--delete", ref, check=False)
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    campaign = json.loads(Path(sys.argv[1]).read_text())
    cases = {p.stem: json.loads(p.read_text()) for p in Path(sys.argv[2]).glob("*.json")}
    out = Path(sys.argv[4])
    repo = os.environ["REPO"]
    if repo != campaign["repo"]:
        raise SystemExit(f"REPO is {repo}, the campaign is for {campaign['repo']}")
    state = camp.new_state(campaign)
    state.update({"live": True, "pr": None, "expect": campaign.get("expect", "block")})
    try:
        run(campaign, cases, repo, Path(sys.argv[3]), state)
    except Exception as e:  # the report must say that the drill itself broke
        print(f"::error::live drill failed: {e}")
        state["error"] = str(e)[:300]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(state, indent=1, ensure_ascii=False))
    print(out.read_text())
    return 0


if __name__ == "__main__":
    sys.exit(main())
