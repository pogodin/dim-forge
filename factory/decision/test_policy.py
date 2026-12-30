#!/usr/bin/env python3
"""Rules of the rules: the constitution holds everywhere, facts can only raise, and a rule change is judged correctly."""
import copy, itertools, pathlib, random, re, tempfile, unittest
import decide as D, facts as F, plants, rule_change as R

POLICY = D.load()
CASES = F.yaml.safe_load(pathlib.Path(__file__).with_name('cases.yaml').read_text())
PATHS = {product: sorted(paths) for product, paths in R.sample_paths(POLICY).items()}
FLAGS = list(itertools.product((False, True), repeat=2))


def level(facts, product, policy=POLICY):
    return D.ORDER.index(D.decide(facts, policy, product)['outcome'])


def changed(edit):
    policy = copy.deepcopy(POLICY)
    edit(policy)
    return policy


def rule(policy, rid):
    return next(r for r in policy['rules'] if r['id'] == rid)


def area(policy, product, name):
    return next(a for a in policy['areas'][product] if a['area'] == name)


class Policy(unittest.TestCase):
    def test_rows_are_well_formed(self):
        lines = POLICY['constitution']['always_owner']
        ids = [r['id'] for r in POLICY['rules'] + lines]
        self.assertEqual(len(ids), len(set(ids)))
        names = {a['area'] for rows in POLICY['areas'].values() for a in rows}
        for r in POLICY['rules'] + lines:
            self.assertLessEqual(set(r), {'id', 'fact', 'area', 'check', 'secrets', 'outcome', 'ask', 'why'}, r['id'])
            self.assertIn(r.get('fact', 'unreadable'), F.KINDS, r['id'])
            self.assertIn(r.get('area', 'ordinary'), names, r['id'])
        for r in POLICY['rules']:
            self.assertIn(r['outcome'], D.ORDER, r['id'])
            self.assertEqual(r['outcome'] == 'ai-clear', bool(r.get('ask')), f'{r["id"]}: a question belongs to ai-clear and only there')

    def test_every_kind_of_fact_is_covered(self):
        named = {r.get('fact') for r in POLICY['rules'] + POLICY['constitution']['always_owner']}
        self.assertEqual(set(F.KINDS) - named, set())

    def test_every_file_has_an_area(self):
        for product, rows in POLICY['areas'].items():
            self.assertEqual(rows[-1]['paths'], ['**'], product)

    def test_the_files_the_constitution_names_exist(self):
        """A renamed file must not lose its protection unnoticed."""
        for a in POLICY['areas']['dim-forge']:
            for pattern in a['paths']:
                if '*' not in pattern:
                    self.assertTrue((F.ROOT / pattern).exists(), f'{a["area"]}: {pattern}')


class Constitution(unittest.TestCase):
    def test_it_holds_for_every_product_place_and_flag(self):
        n = 0
        for line, product, (check, secrets) in itertools.product(POLICY['constitution']['always_owner'], POLICY['areas'], FLAGS):
            for path in PATHS[product]:
                if 'area' in line and D.area_of(POLICY, product, path) != line['area']:
                    continue
                for kind in [line['fact']] if 'fact' in line else set(F.KINDS) - set(POLICY['constitution']['version_bumps']):
                    n += 1
                    self.assertEqual(level([F.fact(kind, path, '', check, secrets)], product), 3, (line['id'], product, path, kind))
        self.assertGreater(n, 1000)

    def test_no_rule_can_lower_it(self):
        generous = changed(lambda p: p['rules'].extend(dict(id=f'X{i}', fact=k, outcome='silent') for i, k in enumerate(F.KINDS)))
        self.assertEqual(level([F.fact('workflow.secret-added', '.github/workflows/x.yml')], 'dim-forge', generous), 3)


class Properties(unittest.TestCase):
    def some(self, rng, product):
        return [F.fact(rng.choice(list(F.KINDS)), rng.choice(PATHS[product]), '', rng.random() < .5, rng.random() < .5) for _ in range(rng.randint(0, 5))]

    def test_one_more_fact_never_lowers_the_outcome_and_order_does_not_matter(self):
        rng = random.Random(1)
        for _ in range(2000):
            product = rng.choice(list(PATHS))
            few, more = self.some(rng, product), self.some(rng, product)
            both = few + more
            rng.shuffle(both)
            self.assertEqual(level(both, product), max(level(few, product), level(more, product)))

    def test_a_flag_never_lowers_the_outcome(self):
        for product in PATHS:
            for kind, path in itertools.product(F.KINDS, PATHS[product]):
                plain = level([F.fact(kind, path)], product)
                self.assertTrue(all(level([F.fact(kind, path, '', *flags)], product) >= plain for flags in FLAGS), (kind, path))

    def test_a_fact_without_a_rule_goes_to_sergey(self):
        empty = {**POLICY, 'rules': []}
        self.assertEqual(level([F.fact('file.changed', 'src/a.ts')], 'gym-tracker', empty), 3)


class Reviewer(unittest.TestCase):
    def test_it_can_raise_but_never_lower(self):
        his = D.decide([F.fact('workflow.secret-added', '.github/workflows/x.yml')], POLICY, 'dim-forge')
        every_rule = [r['id'] for r in POLICY['rules']]
        for verdict in ('approve', 'changes', 'escalate'):
            self.assertEqual(D.final(his, verdict, every_rule), 'owner')
        plain = D.decide([F.fact('file.changed', 'src/a.ts')], POLICY, 'gym-tracker')
        self.assertEqual([D.final(plain, v) for v in ('approve', 'changes', 'escalate')], ['merge', 'changes', 'owner'])

    def test_a_question_it_does_not_clear_goes_to_sergey(self):
        two = D.decide([F.fact('check.config-changed', 'vitest.config.ts'), F.fact('tests.deleted', 'a.test.ts')], POLICY, 'gym-tracker')
        self.assertEqual(sorted(q['rule'] for q in two['questions']), ['R44', 'R45'])
        self.assertEqual([D.final(two, 'approve', c) for c in ([], ['R44'], ['R44', 'R45'])], ['owner', 'owner', 'merge'])


class RuleChange(unittest.TestCase):
    def verdict(self, new, old=POLICY, cases=CASES):
        return R.allowed(old, new, cases)['without_sergey']

    def test_the_same_or_stricter_needs_no_card(self):
        self.assertTrue(self.verdict(POLICY))
        self.assertTrue(self.verdict(changed(lambda p: rule(p, 'R46').update(outcome='owner'))))
        self.assertTrue(self.verdict(changed(lambda p: area(p, 'dim-forge', 'engine')['paths'].append('factory/new.md'))))

    def test_looser_without_his_mark_waits_for_him(self):
        for rid, outcome in (('R21', 'ai-clear'), ('R46', 'report'), ('R60', 'silent')):
            self.assertFalse(self.verdict(changed(lambda p: rule(p, rid).update(outcome=outcome)), cases=[]), rid)

    def test_a_refinement_he_asked_for_needs_no_card(self):
        """The moved schedule of dim-forge#120: before, no rule for it, so it went to him. After: a line in the digest."""
        before = changed(lambda p: p['rules'].remove(rule(p, 'R60')))
        self.assertTrue(self.verdict(POLICY, old=before))
        self.assertFalse(self.verdict(POLICY, old=before, cases=[]))

    def test_the_constitution_is_always_his(self):
        self.assertFalse(self.verdict(changed(lambda p: p['constitution']['always_owner'].pop())))
        self.assertFalse(self.verdict(changed(lambda p: p['constitution']['version_bumps'].append('file.changed'))))

    def test_protected_files_cannot_be_moved_out(self):
        self.assertFalse(self.verdict(changed(lambda p: area(p, 'dim-forge', 'engine')['paths'].remove('CLAUDE.md'))))
        self.assertFalse(self.verdict(changed(lambda p: p['areas']['dim-forge'].insert(0, dict(area='ordinary', paths=['factory/ui-shots/ui-shots.mjs'])))))
        self.assertFalse(self.verdict(changed(lambda p: area(p, 'gym-tracker', 'free-spec')['paths'].append('spec/features/**'))))
        self.assertFalse(self.verdict(changed(lambda p: p['areas'].pop('gym-tracker'))))

    def test_moving_an_ordinary_protected_file_is_seen_as_looser(self):
        self.assertFalse(self.verdict(changed(lambda p: area(p, 'gym-tracker', 'platform-config')['paths'].remove('**/wrangler.toml'))))

    def test_a_pull_request_cannot_bring_its_own_mark(self):
        text = D.POLICY.read_text()
        looser = re.sub(r'(id: R21,.*?outcome: )owner', r'\1silent', text)
        self.assertNotEqual(text, looser)
        mark = '- { case: "x#1", mark: not-needed, facts: [' + ', '.join(f'{{ kind: workflow.step-changed, area: {a["area"]} }}' for rows in POLICY['areas'].values() for a in rows) + '] }\n'
        with tempfile.TemporaryDirectory() as tmp:
            plants.git(tmp, 'init', '-q', '-b', 'main'); plants.git(tmp, 'config', 'user.email', 'a@example.invalid'); plants.git(tmp, 'config', 'user.name', 'a')
            plants.write(tmp, {F.POLICY_FILE: text, F.CASES_FILE: ''}); plants.git(tmp, 'add', '-A'); plants.git(tmp, 'commit', '-qm', 'base')
            plants.git(tmp, 'checkout', '-q', '-b', 'pr')
            plants.write(tmp, {F.POLICY_FILE: looser, F.CASES_FILE: mark}); plants.git(tmp, 'commit', '-qam', 'looser')
            kinds = {f['kind'] for f in F.extract(F.Repo(tmp), 'main', 'pr')}
        self.assertIn('policy.looser', kinds)
        self.assertNotIn('unreadable', kinds)


if __name__ == '__main__':
    unittest.main()
