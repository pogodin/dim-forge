#!/usr/bin/env python3
"""May a change to the rule table merge without Sergey? (factory/decision.md, "How a rule changes")

  the constitution, or the files it protects, change     -> no
  a product is added: which of its files are his?        -> no
  nothing gets looser                                    -> yes
  something gets looser, and he marked every such kind
  of change "not mine" (cases.yaml)                      -> yes
  anything else                                          -> no

A question to the reviewer that is dropped or worded differently counts as looser. "Looser" is computed, not sampled: the table is finite, so every combination of product, area, kind of fact and flags
is judged by the old policy and by the new one.

Usage: rule_change.py OLD.yaml NEW.yaml CASES.yaml
"""
import itertools, json, pathlib, sys
import decide as D, facts as F


def protected_areas(policy):
    return {line['area'] for line in policy['constitution']['always_owner'] if 'area' in line}


def protection_shrinks(old, new):
    """Files the constitution protects by area must stay protected: their patterns may only be added to, and no other
    area may be put, or grow, in front of them (the first matching area wins)."""
    out = []
    guarded = protected_areas(old)
    for product, rows in old['areas'].items():
        if product not in new['areas']:
            out.append(f'{product}: removed from the areas')
            continue
        new_rows = new['areas'][product]
        for row in (r for r in rows if r['area'] in guarded):
            kept = {p for r in new_rows if r['area'] == row['area'] for p in r['paths']}
            out += [f'{product} / {row["area"]}: {p} is no longer protected' for p in row['paths'] if p not in kept]

        def in_front(rows_):
            last = max((i for i, r in enumerate(rows_) if r['area'] in guarded), default=-1)
            return {(r['area'], p) for r in rows_[:last] if r['area'] not in guarded for p in r['paths']}
        out += [f'{product} / {area}: {p} now comes before a protected area' for area, p in sorted(in_front(new_rows) - in_front(rows))]
    return out


def sample_paths(*policies):
    """One made-up path for every pattern in either policy, so that a moved or removed pattern shows up."""
    out = {}
    for policy in policies:
        for product, rows in policy['areas'].items():
            out.setdefault(product, {''}).update(
                p.replace('**/', 'x/').replace('**', 'x/y').replace('*', 'x') for r in rows for p in r['paths'])
    return out


def loosened(old, new):
    """Every combination that the new policy treats less strictly: (product, area before, kind, check, secrets, was, now)."""
    out = set()
    for product, paths in sample_paths(old, new).items():
        if product not in old['areas'] or product not in new['areas']:
            continue
        for path, kind, check, secrets in itertools.product(sorted(paths), F.KINDS, (False, True), (False, True)):
            f = F.fact(kind, path, '', check, secrets)
            (was, before), (now, after) = D.judge(f, old, product), D.judge(f, new, product)
            if was == now == 'ai-clear' and not {r['ask'] for r in before} <= {r['ask'] for r in after}:
                now = 'another question'
            if now == 'another question' or D.ORDER.index(now) < D.ORDER.index(was):
                out.add((product, D.area_of(old, product, path), kind, check, secrets, was, now))
    return sorted(out)


def covered(cases, area, kind, check, secrets):
    """Did he mark this kind of change as not his? Never for more than he saw: a mark made on a job without a secret says
    nothing about a job with one."""
    return any((f['kind'], f['area']) == (kind, area) and bool(f.get('check')) >= check and bool(f.get('secrets')) >= secrets
               for case in cases if case['mark'] == 'not-needed' for f in case['facts'])


def allowed(old, new, cases):
    if json.dumps(old['constitution'], sort_keys=True) != json.dumps(new['constitution'], sort_keys=True):
        return dict(without_sergey=False, why='the constitution changes', details=[])
    added = sorted(set(new['areas']) - set(old['areas']))
    if added:
        return dict(without_sergey=False, why='a new product: which of its files are protected is his to decide', details=added)
    shrinks = protection_shrinks(old, new)
    if shrinks:
        return dict(without_sergey=False, why='the constitution protects fewer files', details=shrinks)
    looser = loosened(old, new)
    refused = sorted({f'{product} / {area or "whole pull request"} / {kind}{" / check" * check}{" / secrets" * secrets}: {was} -> {now}'
                      for product, area, kind, check, secrets, was, now in looser if not covered(cases, area, kind, check, secrets)})
    if refused:
        return dict(without_sergey=False, why='looser without his mark', details=refused)
    return dict(without_sergey=True, why='looser only where he marked "not mine"' if looser else 'nothing gets looser', details=[])


if __name__ == '__main__':
    result = allowed(D.load(sys.argv[1]), D.load(sys.argv[2]), F.yaml.safe_load(pathlib.Path(sys.argv[3]).read_text()) or [])
    print(json.dumps(result, indent=1))
    sys.exit(0 if result['without_sergey'] else 1)
