#!/usr/bin/env python3
"""Step 2 of 3 of the decision mechanism (factory/decision.md): facts + policy -> who decides.

A pure function over data: no git, no network, no AI. The constitution is applied before any rule, so no rule can
lower it. Among everything that matches, the strictest outcome wins, so the order of rules means nothing and one
more fact can never lower a result. A fact that nothing matches goes to the developer.

Usage: decide.py --git-dir DIR --base REV --head REV --product NAME [--labels a,b] [--screens-changed N] [--marks FILE]
Prints one JSON object for the reviewer's workflow and act.sh (see `for_review`). On any error it says `owner`.
"""
import argparse, functools, json, pathlib, re
import facts as F

ORDER = ['silent', 'report', 'ai-clear', 'owner']
NO_RULE = {'id': 'NO-RULE', 'ru': 'такое изменение ещё не описано в правилах'}
POLICY = pathlib.Path(__file__).with_name('policy.yaml')
glob = functools.lru_cache(maxsize=None)(F.W.glob_re)


def parse_policy(text):
    p = F.yaml.safe_load(text)
    if not isinstance(p, dict) or not {'constitution', 'areas', 'rules'} <= set(p):
        raise ValueError('not a policy')
    rows = [row for product in p['areas'].values() for row in product]
    names = {row['area'] for row in rows}
    words = [*p['areas'], *names, *(path for row in rows for path in row['paths'])]
    if not all(isinstance(w, str) and w for w in words) or names & {'unmapped'}:
        raise ValueError('a product, an area and a pattern are words')
    for line in p['rules'] + p['constitution']['always_owner']:
        if line.get('area', rows[0]['area']) not in names or line.get('product', next(iter(p['areas']))) not in p['areas']:
            raise ValueError(f'{line["id"]} names an area or a product that does not exist')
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


def matches(row, fact, area, product):
    """A row names a kind of fact, an area, or both, and may ask for the check or secrets flag, or name one product."""
    return (row.get('product', product) == product and row.get('fact', fact['kind']) == fact['kind'] and row.get('area', area) == area
            and all(fact[flag] for flag in ('check', 'secrets') if row.get(flag)))


def judge(fact, policy, product, area=None):
    """(outcome, the lines that set it): one line, or every question that applies."""
    if area is None:
        area = area_of(policy, product, fact['path'])
    law = policy['constitution']
    for line in law['always_owner']:
        by_area_only = 'fact' not in line
        if matches(line, fact, area, product) and not (by_area_only and fact['kind'] in law['version_bumps']):
            return 'owner', [line]
    hits = [r for r in policy['rules'] if matches(r, fact, area, product)]
    if not hits:
        return 'owner', [NO_RULE]
    outcome = max((r['outcome'] for r in hits), key=ORDER.index)
    lines = [r for r in hits if r['outcome'] == outcome]
    return outcome, lines if outcome == 'ai-clear' else lines[:1]


def decide(facts, policy, product):
    reasons = []
    for f in facts:
        outcome, lines = judge(f, policy, product)
        reasons += [dict(rule=line['id'], outcome=outcome, ask=line.get('ask', ''), ru=line.get('ru', ''),
                         area=area_of(policy, product, f['path']), **f) for line in lines]
    outcome = max((r['outcome'] for r in reasons), key=ORDER.index, default='silent')
    return dict(outcome=outcome,
                reasons=[r for r in reasons if r['outcome'] == outcome and outcome != 'silent'],
                questions=[r for r in reasons if r['outcome'] == 'ai-clear'],
                report=[r for r in reasons if r['outcome'] == 'report'])


def unique(items):
    return list(dict.fromkeys(items))


def plain(text, limit=200):
    """One line without control characters: paths come from the pull request and end up in a prompt and in step outputs."""
    return re.sub(r'\s+', ' ', ''.join(c if c.isprintable() else '?' for c in text))[:limit]


def files(rows, limit=20):
    """The files a question is about. A long list says how many are missing: a "yes" is about all of them."""
    paths = unique(plain(r['path']) for r in rows if r['path'])
    return paths[:limit] + ([f'and {len(paths) - limit} more files, find them all in the diff'] if len(paths) > limit else [])


def mark(rows):
    """What the developer would say with "not mine" about these reasons. The dashboard signs exactly these facts.
    When the constitution is among the reasons, the mark is only kept as an example, so it covers nothing of the table."""
    law = [r for r in rows if r['rule'].startswith('C')]
    rows = law or rows
    facts = unique((r['kind'], r['area'], r['check'], r['secrets']) for r in rows)
    return dict(law=bool(law), ru=unique(r['ru'] for r in rows if r['ru']),
                facts=[dict(kind=k, area=a, check=c, secrets=s) for k, a, c, s in facts])


def for_review(decision, reviewer_mark=None):
    """What the workflow needs: why the change must go to the developer (empty: nothing forces it), the questions the reviewer
    must answer, and whether a merge without them belongs in their digest. `reviewer_mark` is for a card that the reviewer
    raises on its own judgement."""
    owner = decision['reasons'] if decision['outcome'] == 'owner' else []
    asked = {}
    for q in decision['questions']:
        asked.setdefault(q['rule'], []).append(q)
    return dict(
        outcome=decision['outcome'],
        force_reason='; '.join(unique(plain(f"{r['rule']} {r['path'] or 'the pull request'}: {F.KINDS[r['kind']]}") for r in owner))[:900],
        mark=mark(owner) if owner else None,
        reviewer_mark=reviewer_mark,
        questions=[dict(rule=rule, ask=rows[0]['ask'], paths=files(rows), mark=mark(rows))
                   for rule, rows in asked.items()],
        digest=bool(decision['report'] or decision['questions']),
        rules_changed=any(r['kind'] in ('policy.not-looser', 'policy.mark-added') for r in decision['report']),
        notes=unique(plain(f"{r['outcome']}: {r['rule']} {r['path']}: {F.KINDS[r['kind']]} {r['detail']}")
                     for r in owner + decision['questions'] + decision['report']))


def questions_text(questions):
    """The questions as the reviewer reads them (ai-review.yml, and factory/drills/apply.py)."""
    return ' '.join(f"{q['rule']}: {q['ask']}{' [' + ', '.join(q['paths']) + ']' if q['paths'] else ''}" for q in questions) or 'none'


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--git-dir', required=True)
    a.add_argument('--base', required=True)
    a.add_argument('--head', required=True)
    a.add_argument('--product', required=True)
    a.add_argument('--labels', default='')
    a.add_argument('--screens-changed', default='0')
    a.add_argument('--marks', help='the output of marks.py')
    x = a.parse_args()
    try:
        policy = load()
        if x.product not in policy['areas']:
            raise ValueError(f'{x.product} has no areas in policy.yaml')
        signed = json.loads(pathlib.Path(x.marks).read_text()) if x.marks else []
        found = F.extract(F.Repo(x.git_dir), x.base, x.head, [l for l in x.labels.split(',') if l], x.screens_changed, signed=signed)
        by_reviewer = decide([F.fact('ai.owner-type')], policy, x.product)['reasons']
        out = for_review(decide(found, policy, x.product), mark(by_reviewer))
    except Exception as e:   # fail closed
        why = plain(f'the rules could not be applied: {type(e).__name__}: {e}')
        out = dict(outcome='owner', force_reason=why, mark=None, reviewer_mark=None, questions=[], digest=False, rules_changed=False, notes=[why])
    out['questions_text'] = questions_text(out['questions'])
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
