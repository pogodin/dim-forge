#!/usr/bin/env python3
"""Rules of the rules: the constitution holds everywhere, facts can only raise, and a rule change is judged correctly."""
import copy, hashlib, hmac, itertools, json, pathlib, random, re, subprocess, sys, tempfile, unittest
import decide as D, facts as F, marks, plants, rule_change as R

POLICY = D.load()
CASES = F.yaml.safe_load(pathlib.Path(__file__).with_name('cases.yaml').read_text())
PATHS = {product: sorted({''} | {p.replace('**/', 'x/').replace('**', 'x/y').replace('*', 'x') for r in rows for p in r['paths']})   # one made-up path for every pattern
         for product, rows in POLICY['areas'].items()}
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
            self.assertLessEqual(set(r), {'id', 'product', 'fact', 'area', 'check', 'secrets', 'outcome', 'ask', 'why', 'ru'}, r['id'])
            self.assertEqual(bool(r.get('ru')), r.get('outcome', 'owner') in ('owner', 'ai-clear'), f'{r["id"]}: what can become a card has Russian words, and only that')
            self.assertIn(r.get('fact', 'unreadable'), F.KINDS, r['id'])
            self.assertIn(r.get('area', 'ordinary'), names, r['id'])
            self.assertIn(r.get('product', 'dim-forge'), POLICY['areas'], r['id'])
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

    def test_a_fact_without_a_rule_goes_to_the_owner(self):
        empty = {**POLICY, 'rules': []}
        self.assertEqual(level([F.fact('file.changed', 'src/a.ts')], 'gym-tracker', empty), 3)


class ForReview(unittest.TestCase):
    """What act.sh and the reviewer get. What act.sh does with it: factory/scripts/test_ai_review.py."""
    def given(self, *facts, product='dim-forge'):
        return D.for_review(D.decide(list(facts), POLICY, product))

    def test_a_forced_card_says_why_and_what_not_mine_would_mean(self):
        out = self.given(F.fact('workflow.added-powered', '.github/workflows/x.yml', secrets=True), F.fact('file.changed', 'src/a.ts'))
        self.assertEqual(out['force_reason'], 'R15 .github/workflows/x.yml: ' + F.KINDS['workflow.added-powered'])
        self.assertEqual(out['mark']['facts'], [dict(kind='workflow.added-powered', area='github-other', check=False, secrets=True)])
        self.assertFalse(out['mark']['law'])
        self.assertTrue(self.given(F.fact('workflow.secret-added', '.github/workflows/x.yml'))['mark']['law'])

    def test_nothing_is_forced_on_ordinary_work(self):
        out = self.given(F.fact('file.changed', 'src/a.ts'))
        self.assertEqual((out['force_reason'], out['mark'], out['questions'], out['digest']), ('', None, [], False))

    def test_one_question_for_all_its_files(self):
        out = self.given(F.fact('tests.deleted', 'a.test.ts'), F.fact('tests.deleted', 'b.test.ts'), F.fact('check.config-changed', 'vitest.config.ts'))
        self.assertEqual([(q['rule'], q['paths']) for q in out['questions']], [('R45', ['a.test.ts', 'b.test.ts']), ('R44', ['vitest.config.ts'])])
        self.assertTrue(out['digest'])
        self.assertIn('[a.test.ts, b.test.ts]', D.questions_text(out['questions']))

    def test_a_long_list_of_files_says_that_it_is_cut(self):
        out = self.given(*[F.fact('tests.deleted', f'{i}.test.ts') for i in range(25)])
        self.assertEqual(len(out['questions'][0]['paths']), 21)
        self.assertIn('and 5 more files', D.questions_text(out['questions']))

    def test_every_question_that_applies_is_asked(self):
        out = self.given(F.fact('automation.code-changed', 'scripts/x.sh', check=True, secrets=True))
        self.assertEqual(sorted(q['rule'] for q in out['questions']), ['R42', 'R43'])

    def test_a_mark_on_a_card_of_the_constitution_covers_no_rule_of_the_table(self):
        out = self.given(F.fact('ui.screen-changed'), F.fact('workflow.added-powered', '.github/workflows/x.yml'))
        self.assertTrue(out['mark']['law'])
        self.assertEqual([f['kind'] for f in out['mark']['facts']], ['ui.screen-changed'])

    def test_a_file_name_cannot_add_a_line_to_the_outputs(self):
        out = self.given(F.fact('tests.deleted', 'a\nforce_reason=.test.ts'), F.fact('unreadable', 'b\nquestions=none'))
        self.assertNotIn('\n', D.questions_text(out['questions']) + out['force_reason'])

    def test_an_unknown_product_or_an_error_goes_to_the_owner(self):
        for args in (['--product', 'new-app', '--base', 'HEAD', '--head', 'HEAD'], ['--product', 'dim-forge', '--base', 'HEAD', '--head', 'nope']):
            run = subprocess.run([sys.executable, str(D.POLICY.with_name('decide.py')), '--git-dir', str(F.ROOT), *args], capture_output=True, text=True)
            out = json.loads(run.stdout)
            self.assertEqual(out['outcome'], 'owner'); self.assertTrue(out['force_reason'])


KEY = 'k'


def signed(**change):
    entry = dict(case='pogodin/gym-tracker#7', mark='not-needed', date='2026-12-31', sha='a' * 40,
                 facts=[dict(kind='workflow.added-powered', area='github-other', check=False, secrets=True)], **change)
    entry['sig'] = hmac.new(KEY.encode(), marks.signed_text(entry).encode(), hashlib.sha256).hexdigest()
    return entry


class Marks(unittest.TestCase):
    def test_the_dashboard_signs_the_same_text(self):
        """The same example is in dashboard/server/decisions.test.ts."""
        self.assertEqual(marks.signed_text(signed()), 'not-needed pogodin/gym-tracker#7@' + 'a' * 40 + ' workflow.added-powered|github-other|0|1')
        self.assertEqual(signed()['sig'], 'c2747b5a18dbbe5959a179cd1625f358ddbe92cbc9af4e16ee53e3c8832bfe1d')

    def test_only_an_untouched_signed_line_is_valid(self):
        self.assertTrue(marks.valid(signed(), KEY))
        good = signed()
        for broken in ({**good, 'case': 'pogodin/dim-forge#7'}, {**good, 'sha': 'b' * 40}, {**good, 'mark': 'his'}, {**good, 'more': True},
                       {**good, 'facts': [{**good['facts'][0], 'area': 'engine'}]}, {**good, 'facts': [{**good['facts'][0], 'check': True}]},
                       {**good, 'facts': []}, {**good, 'sig': None}, {k: v for k, v in good.items() if k != 'sig'}, 'text', None):
            self.assertFalse(marks.valid(broken, KEY), broken)
        self.assertFalse(marks.valid(good, ''))
        self.assertFalse(marks.valid(good, 'other'))


class RuleChange(unittest.TestCase):
    def verdict(self, new, old=POLICY, cases=CASES):
        return R.allowed(old, new, cases)['without_owner']

    def test_the_same_or_stricter_needs_no_card(self):
        self.assertTrue(self.verdict(POLICY))
        self.assertTrue(self.verdict(changed(lambda p: rule(p, 'R46').update(outcome='owner'))))
        self.assertTrue(self.verdict(changed(lambda p: area(p, 'dim-forge', 'engine')['paths'].append('factory/new.md'))))

    def test_looser_without_their_mark_waits_for_them(self):
        for rid, outcome in (('R21', 'ai-clear'), ('R46', 'report'), ('R60', 'silent')):
            self.assertFalse(self.verdict(changed(lambda p: rule(p, rid).update(outcome=outcome)), cases=[]), rid)

    def test_a_refinement_they_asked_for_needs_no_card(self):
        """The moved schedule of dim-forge#120: before, no rule for it, so it went to them. After: a line in the digest."""
        before = changed(lambda p: p['rules'].remove(rule(p, 'R60')))
        after = changed(lambda p: rule(p, 'R60').update(product='dim-forge'))
        self.assertTrue(self.verdict(after, old=before))
        self.assertFalse(self.verdict(after, old=before, cases=[]))
        self.assertFalse(self.verdict(POLICY, old=before), 'their mark was about dim-forge, not about every product')
        self.assertFalse(self.verdict(changed(lambda p: rule(p, 'R60').update(product='dim-forge', outcome='silent')), old=before), 'a mark still leaves them a line in the digest')

    def test_the_constitution_is_always_his(self):
        self.assertFalse(self.verdict(changed(lambda p: p['constitution']['always_owner'].pop())))
        self.assertFalse(self.verdict(changed(lambda p: p['constitution']['version_bumps'].append('file.changed'))))

    def test_protected_files_cannot_be_moved_out(self):
        self.assertFalse(self.verdict(changed(lambda p: area(p, 'dim-forge', 'engine')['paths'].remove('CLAUDE.md'))))
        self.assertFalse(self.verdict(changed(lambda p: p['areas']['dim-forge'].insert(0, dict(area='ordinary', paths=['factory/ui-shots/ui-shots.mjs'])))))
        self.assertFalse(self.verdict(changed(lambda p: area(p, 'gym-tracker', 'free-spec')['paths'].append('spec/features/**'))))
        self.assertFalse(self.verdict(changed(lambda p: p['areas'].pop('gym-tracker'))))

    def test_a_new_product_is_his(self):
        self.assertFalse(self.verdict(changed(lambda p: p['areas'].update(app=[dict(area='ordinary', paths=['**'])]))))

    def test_a_question_cannot_be_emptied(self):
        self.assertFalse(self.verdict(changed(lambda p: rule(p, 'R43').update(ask='Is it nice?'))))
        self.assertFalse(self.verdict(changed(lambda p: p['rules'].remove(rule(p, 'R43')))))
        self.assertTrue(self.verdict(changed(lambda p: p['rules'].append(dict(id='X', fact='tests.deleted', outcome='ai-clear', ask='And this?', ru=rule(POLICY, 'R45')['ru'])))))

    def test_a_pattern_in_front_of_a_stricter_area_is_looser(self):
        """Which real files two patterns share is unknown, so they always count as sharing some (review of dim-forge#177)."""
        def put_before(name, area_, path):
            def edit(p):
                rows = p['areas'][product]
                rows.insert(next(i for i, r in enumerate(rows) if r['area'] == name), dict(area=area_, paths=[path]))
            return edit
        for product, name, path in (('dim-forge', 'platform-config', 'ops/*/*'), ('gym-tracker', 'platform-config', 'android/app/src/main/And*'), ('dim-forge', 'engine', 'zzz/**')):
            self.assertFalse(self.verdict(changed(put_before(name, 'ordinary', path))), path)
        product = 'dim-forge'
        self.assertTrue(self.verdict(changed(put_before('ordinary', 'ordinary', 'zzz/**'))))

    def test_a_table_with_an_odd_area_product_or_pattern_is_refused(self):
        dump = lambda edit: F.yaml.safe_dump(changed(edit))
        D.parse_policy(dump(lambda p: None))
        for edit in (lambda p: p['areas']['dim-forge'].insert(0, dict(area=None, paths=['ops/*/*'])), lambda p: p['areas']['dim-forge'].insert(0, dict(area='', paths=['ops/*/*'])),
                     lambda p: p['rules'].append(dict(id='X', area=None, fact='file.changed', outcome='silent')),
                     lambda p: p['rules'].append(dict(id='X', area='unmapped', fact='file.changed', outcome='silent')),
                     lambda p: rule(p, 'R24').update(product='dimforge'), lambda p: area(p, 'dim-forge', 'engine')['paths'].append(1)):
            with self.assertRaises((ValueError, TypeError)):
                D.parse_policy(dump(edit))

    def test_a_line_break_in_a_file_name_changes_nothing(self):
        self.assertEqual(D.area_of(POLICY, 'dim-forge', 'dashboard/functions/a\nb/x.ts'), 'engine')
        self.assertEqual(D.area_of(POLICY, 'gym-tracker', 'a\nb'), 'ordinary')

    def test_areas_cannot_change_places(self):
        def swap(p):
            rows = p['areas']['dim-forge']
            rows.sort(key=lambda r: r['area'] != 'reports')
        self.assertFalse(self.verdict(changed(swap)))

    def test_every_move_that_really_happens_is_foreseen(self):
        """Random edits of the areas, checked against real file names: no file changes its area unforeseen."""
        rng = random.Random(7)
        names = [a['area'] for a in POLICY['areas']['dim-forge']]
        paths = ['ops/cloudflare/a.sh', 'factory/digest/CLAUDE.md', 'factory/decision/policy.yaml', 'x/migrations/1.sql', 'docs/decisions/1.md', '.github/x.sh', 'a.ts', 'ops/wrangler.toml']
        patterns = ['ops/**', '**/*.md', 'factory/**', '*.ts', '**/migrations/*', '.github/*', 'docs/**']
        seen = 0
        for _ in range(1500):
            rows = copy.deepcopy(POLICY['areas']['dim-forge'])
            for _ in range(rng.randint(1, 3)):
                edit = rng.randrange(4)
                if edit == 0: rows.insert(rng.randrange(len(rows) + 1), dict(area=rng.choice(names), paths=[rng.choice(patterns)]))
                elif edit == 1: rows.insert(rng.randrange(len(rows)), rows.pop(rng.randrange(len(rows))))
                elif edit == 2: rows.pop(rng.randrange(len(rows)))
                else: rng.choice(rows)['paths'].insert(0, rng.choice(patterns))
            policy = {**POLICY, 'areas': {**POLICY['areas'], 'dim-forge': rows}}
            foreseen = R.moves(POLICY['areas']['dim-forge'], rows)
            for path in paths:
                move = D.area_of(POLICY, 'dim-forge', path), D.area_of(policy, 'dim-forge', path)
                seen += move[0] != move[1]
                self.assertIn(move, foreseen, (path, rows))
        self.assertGreater(seen, 500)

    def test_the_words_on_their_card_cannot_be_changed_for_them(self):
        self.assertFalse(self.verdict(changed(lambda p: rule(p, 'R24').update(ru='мелкая правка'))))
        self.assertFalse(self.verdict(changed(lambda p: rule(p, 'R45').update(ru='мелкая правка', outcome='owner'))))
        self.assertFalse(self.verdict(changed(lambda p: p['rules'].append(dict(id='X', fact='tests.deleted', outcome='ai-clear', ask='And this?', ru='мелкая правка')))))
        everything = [dict(case='o/dim-forge#1', mark='not-needed', facts=[dict(kind='file.changed', area='platform-config', check=True, secrets=True)]),
                      dict(case='o/gym-tracker#1', mark='not-needed', facts=[dict(kind='file.changed', area='platform-config', check=True, secrets=True)])]
        self.assertFalse(self.verdict(changed(lambda p: rule(p, 'R24').update(ru='мелкая правка')), cases=everything), 'a mark is not about words')

    def test_moving_an_ordinary_protected_file_is_seen_as_looser(self):
        self.assertFalse(self.verdict(changed(lambda p: area(p, 'gym-tracker', 'platform-config')['paths'].remove('**/wrangler.toml'))))

    def test_a_mark_never_covers_more_than_they_saw(self):
        case = dict(case='o/gym-tracker#1', mark='not-needed', facts=[dict(kind='workflow.step-changed', area='github-other', check=True, secrets=False)])
        self.assertTrue(R.covered([case], 'gym-tracker', 'github-other', 'workflow.step-changed', True, False))
        self.assertTrue(R.covered([case], 'gym-tracker', 'github-other', 'workflow.step-changed', False, False))
        self.assertFalse(R.covered([case], 'gym-tracker', 'github-other', 'workflow.step-changed', True, True))
        self.assertFalse(R.covered([case], 'gym-tracker', 'ordinary', 'workflow.step-changed', True, False))
        for other in ('o/dim-forge#1', 'o/my-gym-tracker#1', 'o/gym-tracker'):
            self.assertFalse(R.covered([{**case, 'case': other}], 'gym-tracker', 'github-other', 'workflow.step-changed', True, False), other)
        self.assertFalse(R.covered([{**case, 'mark': 'his'}], 'gym-tracker', 'github-other', 'workflow.step-changed', True, False))

    def kinds(self, policy, cases, valid=()):
        """The facts of a pull request that changes the table and the list of answers."""
        with tempfile.TemporaryDirectory() as tmp:
            plants.git(tmp, 'init', '-q', '-b', 'main'); plants.git(tmp, 'config', 'user.email', 'a@example.invalid'); plants.git(tmp, 'config', 'user.name', 'a')
            dump = lambda x: F.yaml.safe_dump(x, sort_keys=False)
            plants.write(tmp, {F.POLICY_FILE: dump(POLICY), F.CASES_FILE: dump(CASES)}); plants.git(tmp, 'add', '-A'); plants.git(tmp, 'commit', '-qm', 'base')
            plants.git(tmp, 'checkout', '-q', '-b', 'pr')
            plants.write(tmp, {F.POLICY_FILE: dump(policy), F.CASES_FILE: dump(cases)}); plants.git(tmp, 'commit', '-qam', 'change')
            found = {f['kind'] for f in F.extract(F.Repo(tmp), 'main', 'pr', signed=valid)}
        self.assertNotIn('unreadable', found)
        return found & {'policy.looser', 'policy.not-looser', 'policy.mark-added'}

    def test_a_looser_rule_with_their_signed_answer_needs_no_card(self):
        """Both in one pull request: the line they signed, and the rule it allows."""
        words = rule(POLICY, 'R15')

        def loosen(p):   # only what they marked: a new workflow with a secret that is no check, in gym-tracker
            p['rules'].remove(rule(p, 'R15'))
            p['rules'] += [{**words, 'check': True}, {**words, 'id': 'R15a', 'product': 'dim-forge'},
                           dict(id='R15b', product='gym-tracker', fact='workflow.added-powered', area='github-other', outcome='report')]
        mark = signed()
        self.assertEqual(self.kinds(changed(loosen), CASES + [mark], [mark]), {'policy.not-looser', 'policy.mark-added'})
        wider = changed(lambda p: rule(p, 'R15').update(outcome='report'))
        self.assertEqual(self.kinds(wider, CASES + [mark], [mark]), {'policy.looser', 'policy.mark-added'})
        self.assertEqual(self.kinds(POLICY, CASES + [mark], [mark]), {'policy.mark-added'})

    def test_a_pull_request_cannot_bring_its_own_mark(self):
        only_a_line = self.kinds(POLICY, CASES + [signed()])
        self.assertEqual(only_a_line, {'policy.looser'})
        self.assertEqual(self.kinds(changed(lambda p: rule(p, 'R46').update(outcome='report')), CASES + [{**signed(), 'facts': [dict(kind='dependency.added', area=a, check=True, secrets=True) for a in {x['area'] for rows in POLICY['areas'].values() for x in rows}]}]), {'policy.looser'})

    def test_his_answers_are_not_edited(self):
        for cases in ([], [{**CASES[0], 'facts': []}], [{**CASES[0], 'mark': 'his'}]):
            self.assertEqual(self.kinds(POLICY, cases, cases), {'policy.looser'})


if __name__ == '__main__':
    unittest.main()
