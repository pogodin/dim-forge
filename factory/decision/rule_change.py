#!/usr/bin/env python3
"""May a change to the rule table merge without the developer? (factory/decision.md, "How a rule changes")

  the constitution, or the files it protects, change     -> no
  a product is added or removed                          -> no
  nothing gets looser                                    -> yes
  something gets looser, and they marked every such kind
  of change "not mine" (cases.yaml)                      -> yes
  anything else                                          -> no

A question to the reviewer that is dropped or worded differently counts as looser, and so do other words on their card.
Nothing is sampled: every combination of product, area, kind of fact and flags is judged by the old policy and by the new
one, and for the patterns every move of a file from one area to another that the change makes possible.

Usage: rule_change.py OLD.yaml NEW.yaml CASES.yaml
"""
import itertools, json, pathlib, re, sys
import decide as D, facts as F


PULL_REQUEST = ''   # the area of a fact about the whole pull request
REST = ('**', 'unmapped')


def ordered(rows):
    """{(pattern, area): place}, in the order in which patterns are tried."""
    out = {}
    for entry in [(p, r['area']) for r in rows for p in r['paths']] + [REST]:
        out.setdefault(entry, len(out))
        if entry[0] == '**':
            break   # nothing reaches what comes after it
    return out


def moves(old_rows, new_rows):
    """Every (area before, area now) that some file may get, without guessing file names: which patterns overlap is not
    worked out, so two patterns always count as overlapping. A file leaves the pattern (q, B) that caught it for (p, A) only if
      (q, B) is gone, or (p, A) is new and stands before it, or the two changed places."""
    old, new = ordered(old_rows), ordered(new_rows)
    out = {(PULL_REQUEST, PULL_REQUEST)} | {(area, area) for _, area in [*old, *new]}
    for was, now in itertools.product(old, new):
        gone = was not in new
        before_it_now = not gone and new[now] < new[was]
        if gone or before_it_now and (now not in old or old[now] > old[was]):
            out.add((was[1], now[1]))
    return out


def unprotected(old, new):
    """Files that the constitution protects by their area and that may leave it."""
    guarded = {line['area'] for line in old['constitution']['always_owner'] if 'area' in line}
    return sorted(f'{product} / {was}: some files may become "{now}"' for product, rows in old['areas'].items() if product in new['areas']
                  for was, now in moves(rows, new['areas'][product]) if was in guarded and now not in guarded)


def weaker(old_lines, was, new_lines, now, law):
    """How the new judgement is less than the old one: its new outcome, or what is lost although the outcome stays. None: it is not."""
    if D.ORDER.index(now) < D.ORDER.index(was):
        return now
    if was == now == 'ai-clear' and not {r['ask'] for r in old_lines} <= {r['ask'] for r in new_lines}:
        return 'another question'
    # The words of a rule stand next to their "not mine", so they must have seen them. Those of the constitution they have seen.
    if was in ('ai-clear', 'owner') and not {r['ru'] for r in new_lines if r not in law and r is not D.NO_RULE} <= {r['ru'] for r in old_lines}:
        return OTHER_WORDS
    return None


OTHER_WORDS = 'other words on their card'


def loosened(old, new):
    """Every combination that the new policy treats less strictly: (product, area before, area now, kind, check, secrets, was, now)."""
    out, law = set(), new['constitution']['always_owner']
    for product in old['areas'].keys() & new['areas'].keys():
        for (area, area_now), kind, check, secrets in itertools.product(
                moves(old['areas'][product], new['areas'][product]), F.KINDS, (False, True), (False, True)):
            f = F.fact(kind, '', '', check, secrets)
            (was, before), (now, after) = D.judge(f, old, product, area), D.judge(f, new, product, area_now)
            less = weaker(before, was, after, now, law)
            if less:
                out.add((product, area, area_now, kind, check, secrets, was, less))
    return sorted(out)


def covered(cases, product, area, kind, check, secrets):
    """Did they mark this kind of change as not their? Only in the product of their card, and never for more than they saw: a mark
    made on a job without a secret says nothing about a job with one."""
    return any((f['kind'], f['area']) == (kind, area) and bool(f.get('check')) >= check and bool(f.get('secrets')) >= secrets
               for case in cases if case['mark'] == 'not-needed' and re.fullmatch(rf'(?:[^/]+/)?{re.escape(product)}#\d+', case['case'])
               for f in case['facts'])


def allowed(old, new, cases):
    if json.dumps(old['constitution'], sort_keys=True) != json.dumps(new['constitution'], sort_keys=True):
        return dict(without_sergey=False, why='the constitution changes', details=[])
    if set(old['areas']) != set(new['areas']):
        return dict(without_sergey=False, why='a product is added or removed: which of its files are protected is theirs to decide',
                    details=sorted(set(old['areas']) ^ set(new['areas'])))
    open_ = unprotected(old, new)
    if open_:
        return dict(without_sergey=False, why='the constitution may protect fewer files', details=open_)
    looser = loosened(old, new)
    # "Decide it without me" still leaves them a line in the digest, so a mark never allows silence.
    refused = sorted({f'{product} / {area or "whole pull request"}{f" -> {area_now}" * (area != area_now)} / {kind}{" / check" * check}{" / secrets" * secrets}: {was} -> {now}'
                      for product, area, area_now, kind, check, secrets, was, now in looser
                      if now in ('silent', OTHER_WORDS) or not covered(cases, product, area, kind, check, secrets)})
    if refused:
        return dict(without_sergey=False, why='looser without their mark', details=refused)
    return dict(without_sergey=True, why='looser only where they marked "not mine"' if looser else 'nothing gets looser', details=[])


if __name__ == '__main__':
    result = allowed(D.load(sys.argv[1]), D.load(sys.argv[2]), F.yaml.safe_load(pathlib.Path(sys.argv[3]).read_text()) or [])
    print(json.dumps(result, indent=1))
    sys.exit(0 if result['without_sergey'] else 1)
