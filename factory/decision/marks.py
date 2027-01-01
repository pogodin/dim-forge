#!/usr/bin/env python3
"""Which of the developer's answers in cases.yaml carry their signature? (factory/decision.md, "Their answers become cases")

The dashboard signs an answer with DECISION_SIGNING_KEY, which agents do not have, so an agent can copy the line into a
pull request but cannot write one. Runs from main; reads the pull request only as data.

Usage: DECISION_SIGNING_KEY=... marks.py --git-dir DIR --head REV   prints the entries with a valid signature as JSON
"""
import argparse, hashlib, hmac, json, os, re
import facts as F

KEYS = {'case', 'mark', 'date', 'sha', 'facts', 'sig'}


def signed_text(entry):
    """Must match markText in dashboard/server/decisions.ts. It never looks like the text of an approval (repo#pr@sha)."""
    facts = ','.join(f'{f["kind"]}|{f["area"]}|{int(f["check"])}|{int(f["secrets"])}' for f in entry['facts'])
    return f'not-needed {entry["case"]}@{entry["sha"]} {facts}'


def valid(entry, key):
    try:
        if not key or set(entry) != KEYS or entry['mark'] != 'not-needed' or not entry['facts']:
            return False
        if not re.fullmatch(r'[\w.-]+/[\w.-]+#\d+', entry['case']) or not re.fullmatch(r'[0-9a-f]{40}', entry['sha']):
            return False
        for f in entry['facts']:
            if set(f) != {'kind', 'area', 'check', 'secrets'} or not re.fullmatch(r'[a-z-]*', f['area']) \
                    or type(f['check']) is not bool or type(f['secrets']) is not bool:
                return False
        return hmac.compare_digest(hmac.new(key.encode(), signed_text(entry).encode(), hashlib.sha256).hexdigest(), entry['sig'])
    except (TypeError, KeyError, AttributeError):
        return False


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--git-dir', required=True)
    a.add_argument('--head', required=True)
    x = a.parse_args()
    try:
        entries = F.yaml.safe_load(F.Repo(x.git_dir).show(x.head, F.CASES_FILE) or '') or []
        found = [e for e in entries if valid(e, os.environ.get('DECISION_SIGNING_KEY', ''))]
    except Exception:   # not readable: nothing is signed, and facts.py sends the file to the developer
        found = []
    print(json.dumps(found, default=str))


if __name__ == '__main__':
    main()
