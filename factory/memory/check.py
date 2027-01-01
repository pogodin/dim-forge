#!/usr/bin/env python3
"""Compares products with the practices the developer accepted (factory/memory.md).

    check.py --validate          practices.yaml and the product files are consistent
    check.py PRODUCT DIR         compare the product checked out in DIR; prints the result as JSON

The product's files are only read, never executed.
"""
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent


def load(path):
    return yaml.safe_load(Path(path).read_text())


def without_comments(text):
    """Drops whole-line comments, so that text left only in a comment does not count as evidence."""
    return "\n".join(line for line in text.splitlines() if not re.match(r"\s*(#|//|\*|/\*|<!--)", line))


def can_be_switched_off(name, jobs):
    """True when the job, or a job it waits for, runs only if a repository variable says so."""
    job = jobs.get(name) or {}
    needs = job.get("needs") or []
    return "vars." in str(job.get("if", "")) or any(
        can_be_switched_off(n, jobs) for n in ([needs] if isinstance(needs, str) else needs))


def agent_limits(root, product=None):
    """P-3. An agent works in a job when one of its steps uses claude-code-action."""
    problems = []
    for path in sorted(root.glob(".github/workflows/*.y*ml")):
        jobs = (load(path) or {}).get("jobs") or {}
        for name, job in jobs.items():
            if not any("claude-code-action" in str(step.get("uses", "")) for step in job.get("steps") or []):
                continue
            missing = [what for what, there in (("time limit", "timeout-minutes" in job),
                                                ("off switch", can_be_switched_off(name, jobs))) if not there]
            if missing:
                problems.append(f"{path.name} ({name}): no {' and no '.join(missing)}")
    return ("missing", "; ".join(problems)) if problems else ("ok", "")


def main_locked(root, product):
    """P-4. Asks GitHub whether main is protected; an answer it could not get is not an "ok"."""
    run = subprocess.run(["gh", "api", f"repos/{product['repo']}/branches/main", "--jq", ".protected"],
                         capture_output=True, text=True)
    if run.returncode:
        return "missing", "GitHub did not say whether main is locked"
    return ("ok", "") if run.stdout.strip() == "true" else ("missing", "main is not locked")


def pinned_tools(root, product=None):
    """P-6. GitHub's own actions may stay on a version tag; everybody else's need a full commit hash."""
    problems = set()
    for path in sorted(root.glob(".github/workflows/*.y*ml")):
        text = without_comments(path.read_text())
        for ref in re.findall(r"^\s*(?:-\s*)?uses:\s*[\"']?([^\s\"'#]+)", text, re.M):
            if not ref.startswith(("actions/", "github/", "./")) and not re.search(r"@[0-9a-f]{40}$", ref):
                problems.add(f"{path.name}: {ref} is not pinned to a commit")
        if re.search(r"(curl|wget)[^\n]*\|\s*(sudo\s+)?(ba)?sh\b", text):
            problems.add(f"{path.name}: runs an installer straight from the internet")
    return ("missing", "; ".join(sorted(problems))) if problems else ("ok", "")


def environments(root, product=None):
    """P-19. Compares [env.dev] and [env.prod] of a Cloudflare Worker by the names of what they use."""
    config = next(iter(sorted(p for p in root.glob("**/wrangler.toml") if "node_modules" not in p.parts)), None)
    if not config:
        return "missing", "no wrangler.toml describes the environments"
    envs = tomllib.loads(config.read_text()).get("env") or {}
    problems, names = [], {}
    for env in ("dev", "prod"):
        if env not in envs:
            problems.append(f"no environment {env} in {config.relative_to(root)}")
            continue
        found = {"server": envs[env].get("name"), "Firebase project": (envs[env].get("vars") or {}).get("FIREBASE_PROJECT_ID")}
        for i, db in enumerate(envs[env].get("d1_databases") or []):
            found[f"database {i + 1}"] = db.get("database_name")
        if (root / "android").is_dir() and not found["Firebase project"]:
            problems.append(f"{env} names no Firebase project")
        names[env] = {what: name for what, name in found.items() if name}
        problems += [f"the {what} of {env} is called {name}" for what, name in names[env].items()
                     if env not in re.split(r"[-_.]", name)]
    shared = set(names.get("dev", {}).values()) & set(names.get("prod", {}).values())
    problems += [f"dev and prod share {name}" for name in sorted(shared)]
    return ("missing", "; ".join(problems)) if problems else ("ok", "")


CHECKS = {"environments": environments, "agent_limits": agent_limits, "main_locked": main_locked, "pinned_tools": pinned_tools}


def declared(root, item):
    if not item:
        return "missing", "the product file does not say what implements it"
    path = root / item["path"]
    if not path.is_file() or item["contains"] not in without_comments(path.read_text(errors="replace")):
        return "missing", f"`{item['contains']}` is no longer in {item['path']}"
    return "declared", item["path"]


def check(product, root, practices):
    """One row per practice that applies: ok (found by a script), declared (only seen to exist) or missing."""
    rows = []
    for p in practices:
        if p.get("needs") and p["needs"] not in product["capabilities"]:
            continue
        if p["check"] == "declared":
            status, detail = declared(root, (product.get("declared") or {}).get(p["id"]))
        else:
            status, detail = CHECKS[p["check"]](root, product)
        rows.append({"id": p["id"], "rule": p["rule"], "status": status, "detail": detail})
    return rows


def validate(registry, products):
    errors, seen = [], {}
    for p in registry["practices"]:
        if p["id"] in seen:
            errors.append(f"{p['id']} is used twice")
        seen[p["id"]] = p
        if not p.get("decided"):
            errors.append(f"{p['id']}: no record of the developer's decision")
        if p["check"] != "declared" and p["check"] not in CHECKS:
            errors.append(f"{p['id']}: unknown check {p['check']}")
        if p.get("needs") and p["needs"] not in registry["capabilities"]:
            errors.append(f"{p['id']}: unknown capability {p['needs']}")
    for name, product in products.items():
        errors += [f"{name}: unknown capability {c}" for c in product["capabilities"] if c not in registry["capabilities"]]
        for i, item in (product.get("declared") or {}).items():
            if seen.get(i, {}).get("check") != "declared":
                errors.append(f"{name}: {i} is not a declared practice")
            if not (item.get("path") and item.get("contains")):
                errors.append(f"{name}: {i} needs path and contains")
    return errors


def main(args):
    registry = load(HERE / "practices.yaml")
    products = {f.stem: load(f) for f in sorted((HERE / "products").glob("*.yaml"))}
    errors = validate(registry, products)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    if args == ["--validate"]:
        print("Consistent.")
        return 0
    name, root = args
    print(json.dumps({"product": name, "rows": check(products[name], Path(root), registry["practices"])}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
