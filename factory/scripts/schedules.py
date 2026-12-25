#!/usr/bin/env python3
"""Scheduled workflows of a repository that did not start in time (factory/schedules.md).

GitHub starts scheduled jobs hours late and sometimes skips one, without telling anyone. There is no list to maintain:
every workflow file with a `cron:` line is watched.

  schedules.py OWNER/REPO            JSON list of what is late, switched off, or was started by this watch in the last day
  schedules.py OWNER/REPO --start    also starts the late ones (needs a token with actions: write)
"""
import base64
import json
import re
import subprocess
import sys
from datetime import datetime, timezone

CRON = re.compile(r"^\s*-\s*cron:\s*['\"]([^'\"]+)['\"]", re.M)
BOT = "github-actions[bot]"
DAY = 24


def allowed_hours(cron):
    """Longest normal time between two starts, plus slack. GitHub was seen up to 7.5 hours late."""
    _, _, day, _, weekday = cron.split()
    if weekday != "*":
        return 7 * DAY + 24
    if day != "*":
        return 31 * DAY + 48
    return DAY + 12   # more often than daily is judged like daily: single skipped slots do not matter


def gh(path, *args):
    done = subprocess.run(["gh", "api", path, *args], capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError(f"{path}: {done.stderr.strip()[:300]}")
    return json.loads(done.stdout) if done.stdout.strip() else None


def hours_since(stamp, now):
    return (now - datetime.fromisoformat(stamp.replace("Z", "+00:00"))).total_seconds() / 3600


def judge(name, text, workflow, runs, now):
    """One line of the report, or None when all is well. runs: starts by schedule or by hand on main, newest first."""
    crons = CRON.findall(text)
    if not crons:
        return None
    item = {"file": name, "last_start": runs[0]["created_at"] if runs else None}
    if workflow["state"] != "active":
        return {**item, "state": "switched off"}
    since = hours_since(runs[0]["created_at"] if runs else workflow["created_at"], now)
    if since > min(map(allowed_hours, crons)):
        return {**item, "state": "late", "hours": round(since), "can_start": bool(re.search(r"^\s*workflow_dispatch:", text, re.M))}
    if runs and runs[0]["event"] == "workflow_dispatch" and (runs[0].get("actor") or {}).get("login") == BOT and since <= DAY:
        return {**item, "state": "started by the watch"}
    return None


def report(repo, now):
    workflows = {w["path"]: w for w in gh(f"repos/{repo}/actions/workflows?per_page=100")["workflows"]}
    out = []
    for file in gh(f"repos/{repo}/contents/.github/workflows"):
        workflow = workflows.get(file["path"])
        if not workflow or not file["name"].endswith((".yml", ".yaml")):
            continue
        text = base64.b64decode(gh(f"repos/{repo}/contents/{file['path']}")["content"]).decode()
        if not CRON.search(text):
            continue
        runs = []
        for event in ("schedule", "workflow_dispatch"):
            runs += gh(f"repos/{repo}/actions/workflows/{file['name']}/runs?branch=main&event={event}&per_page=1")["workflow_runs"]
        runs.sort(key=lambda r: r["created_at"], reverse=True)
        item = judge(file["name"], text, workflow, runs, now)
        if item:
            out.append({"repo": repo, **item})
    return out


def main():
    repo, start = sys.argv[1], "--start" in sys.argv[2:]
    items, failed = report(repo, datetime.now(timezone.utc)), False
    for item in items if start else []:
        if item["state"] == "late" and item["can_start"]:
            try:
                gh(f"repos/{repo}/actions/workflows/{item['file']}/dispatches", "-X", "POST", "-f", "ref=main")
                item["state"] = "started by the watch"
            except RuntimeError as error:
                failed = True
                print(f"::error::Could not start {error}", file=sys.stderr)
    print(json.dumps(items, indent=1))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
