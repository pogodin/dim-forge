#!/usr/bin/env python3
"""Step 2 of 3 of the decision mechanism (factory/decision.md): facts + policy -> who decides.

A pure function over data: no git, no network, no AI. The constitution is applied before any rule, so no rule can
lower it. Among everything that matches, the strictest outcome wins, so the order of rules means nothing and one
more fact can never lower a result. A fact that nothing matches goes to Sergey.

Usage: decide.py --git-dir DIR --base REV --head REV --product NAME [--labels a,b] [--screens-changed N]
"""
import argparse, functools, json, pathlib
import facts as F

ORDER = ['silent', 'report', 'ai-clear', 'owner']
POLICY = pathlib.Path(__file__).with_name('policy.yaml')
glob = functools.lru_cache(maxsize=None)(F.today.glob_re)


def parse_policy(text):
    p = F.yaml.safe_load(text)
    if not isinstance(p, dict) or not {'constitution', 'areas', 'rules'} <= set(p):
        raise ValueError('not a policy')
    return p


def load(path=POLICY):
    return parse_policy(pathlib.Path(path).read_text())


def area_of(policy, product, path):
    """The first area whose pattern matches. '' for a fact about the whole pull request."""
    if not path:
        return ''
    for row in policy['areas'][product]:
        if any(glob(p).match(path) for p in row['paths']):
            return row['area']
    return 'unmapped'


def matches(row, fact, area):
    """A row names a kind of fact, an area, or both, and may ask for the check or secrets flag."""
    return (row.get('fact', fact['kind']) == fact['kind'] and row.get('area', area) == area
            and all(fact[flag] for flag in ('check', 'secrets') if row.get(flag)))


def judge(fact, policy, product):
    """(outcome, id of the line that set it, question for the reviewer)"""
    area = area_of(policy, product, fact['path'])
    law = policy['constitution']
    for line in law['always_owner']:
        by_area_only = 'fact' not in line
        if matches(line, fact, area) and not (by_area_only and fact['kind'] in law['version_bumps']):
            return 'owner', line['id'], ''
    hits = [r for r in policy['rules'] if matches(r, fact, area)]
    if not hits:
        return 'owner', 'NO-RULE', ''
    best = max(hits, key=lambda r: ORDER.index(r['outcome']))
    return best['outcome'], best['id'], best.get('ask', '')


def decide(facts, policy, product):
    reasons = []
    for f in facts:
        outcome, rule, ask = judge(f, policy, product)
        reasons.append(dict(rule=rule, outcome=outcome, ask=ask, **f))
    outcome = max((r['outcome'] for r in reasons), key=ORDER.index, default='silent')
    return dict(outcome=outcome,
                reasons=[r for r in reasons if r['outcome'] == outcome and outcome != 'silent'],
                questions=[dict(rule=r['rule'], ask=r['ask'], path=r['path']) for r in reasons if r['outcome'] == 'ai-clear'])


def final(decision, verdict='approve', cleared=()):
    """What happens once the reviewer has spoken. It can raise, and it can clear a question by its rule id. It can
    never lower `owner`, and a question it did not clear goes to Sergey."""
    if decision['outcome'] == 'owner' or verdict == 'escalate':
        return 'owner'
    if verdict != 'approve':
        return 'changes'
    if any(q['rule'] not in cleared for q in decision['questions']):
        return 'owner'
    return 'merge'


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--git-dir', required=True)
    a.add_argument('--base', required=True)
    a.add_argument('--head', required=True)
    a.add_argument('--product', required=True)
    a.add_argument('--labels', default='')
    a.add_argument('--screens-changed', default='0')
    x = a.parse_args()
    found = F.extract(F.Repo(x.git_dir), x.base, x.head, [l for l in x.labels.split(',') if l], x.screens_changed)
    print(json.dumps(decide(found, load(), x.product), indent=1))


if __name__ == '__main__':
    main()
