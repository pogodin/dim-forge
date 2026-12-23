#!/usr/bin/env python3
"""Shadow run (factory/decision.md): what the new mechanism would have decided about recent pull requests, beside what
really happened. Reads GitHub and git; changes nothing.

For each product it needs a clone with full history. Merged pull requests are judged at their merge commit, others
against today's `main`. The reviewer's answers to `ai-clear` questions do not exist yet, so those count apart.

Usage: shadow.py --since 2026-12-23 --product pogodin/dim-forge=DIR [--product ...] [--json FILE]
Prints Markdown.
"""
import argparse, collections, json, re, subprocess
import decide as D, facts as F

SAY = {'owner': 'Sergey', 'ai-clear': 'question to the reviewer', 'report': 'agents, digest line', 'silent': 'agents'}
BOT = 'github-actions[bot]'
MECHANISM = re.compile(r'^(\.github/(ai-review/|workflows/ai-review\.yml)|factory/(decision|autonomy|review-policy|gates))')


def api(path):
    return json.loads(subprocess.run(['gh', 'api', path], check=True, capture_output=True, text=True).stdout)


def pages(path):
    n = 1
    while True:
        got = api(f'{path}{"&" if "?" in path else "?"}per_page=100&page={n}')
        yield from got
        if len(got) < 100:
            return
        n += 1


def recent(repo, since):
    for pr in pages(f'repos/{repo}/pulls?state=all&base=main&sort=updated&direction=desc'):
        if pr['updated_at'] < since:
            return
        if pr['draft'] or (pr['closed_at'] and not pr['merged_at']) or (pr['merged_at'] or pr['created_at']) < since:
            continue
        yield pr


def really(repo, number):
    """Was there a card, how many screens differed, and did a fixed rule or the reviewer send it?"""
    card = any(e['event'] == 'labeled' and e['label']['name'] == 'needs-decision' for e in pages(f'repos/{repo}/issues/{number}/events'))
    words = [c['body'] for c in pages(f'repos/{repo}/issues/{number}/comments') if c['user']['login'] == BOT]
    screens = max([int(n) for w in words for n in re.findall(r'Screens that look different: (\d+)', w)], default=0)
    return card, screens, any('_Automatic rule:' in w for w in words)


def judge(repo, folder, pr, policy):
    product, number = repo.split('/')[1], pr['number']
    git = F.Repo(folder).git
    if pr['merged_at']:
        git('fetch', '-q', 'origin', pr['merge_commit_sha'])
        base, head = pr['merge_commit_sha'] + '^', pr['merge_commit_sha']
    else:
        git('fetch', '-q', 'origin', '+refs/heads/main:refs/remotes/origin/main', f'+refs/pull/{number}/head:refs/shadow/{number}')
        base, head = 'refs/remotes/origin/main', f'refs/shadow/{number}'
    card, screens, by_rule = really(repo, number)
    new = D.decide(F.extract(F.Repo(folder), base, head, [l['name'] for l in pr['labels']], screens), policy, product)
    changed = git('diff', '--name-only', '--no-renames', git('merge-base', base, head).strip(), head).splitlines()
    return dict(pr=f'{product}#{number}', url=pr['html_url'], title=pr['title'], merged=bool(pr['merged_at']),
                card=card, sent_by=('a rule' if by_rule else 'the reviewer') if card else '', new=new['outcome'],
                why=sorted({f'{r["rule"]} {F.KINDS[r["kind"]]}' for r in new['reasons']}),
                about_the_mechanism=any(MECHANISM.match(p) for p in changed))


def agreement(row):
    if row['new'] == 'ai-clear':
        return 'question'
    if (row['new'] == 'owner') == row['card']:
        return 'same'
    if row['new'] == 'owner':
        return 'only the new rules ask him'
    return 'only today asks him' + (' (the reviewer did)' if row['sent_by'] == 'the reviewer' else '')


def cell(text):
    return re.sub(r'[|\n\r]+', ' ', text).replace('<', '&lt;').replace('@', '@\u200b')


def report(rows, since):
    counts = collections.Counter(agreement(r) for r in rows)
    cards, new_cards = sum(r['card'] for r in rows), sum(r['new'] == 'owner' for r in rows)
    out = [f'# Decision mechanism: shadow run since {since}', '',
           f'{len(rows)} pull requests. Cards today: {cards}, of them about the mechanism itself: {sum(r["card"] and r["about_the_mechanism"] for r in rows)}. '
           f'Cards by the new rules: {new_cards}, plus {counts["question"]} that depend on an answer of the reviewer.', '',
           '| Pull request | Today | New rules | Same? | Why (new rules) |', '|---|---|---|---|---|']
    for r in rows:
        now = f'Sergey, sent by {r["sent_by"]}' if r['card'] else 'agents' if r['merged'] else 'open, no card'
        out.append(f'| [{r["pr"]}]({r["url"]}) {cell(r["title"])} | {now} | {SAY[r["new"]]} | {agreement(r)} | {cell("; ".join(r["why"]))} |')
    return '\n'.join(out)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--since', required=True, help='date or time, UTC')
    a.add_argument('--product', action='append', required=True, metavar='OWNER/NAME=DIR')
    a.add_argument('--json')
    x = a.parse_args()
    policy, rows = D.load(), []
    for repo, folder in (p.split('=', 1) for p in x.product):
        rows += [judge(repo, folder, pr, policy) for pr in recent(repo, x.since)]
    if x.json:
        with open(x.json, 'w') as f:
            json.dump(rows, f, indent=1)
    print(report(rows, x.since))


if __name__ == '__main__':
    main()
