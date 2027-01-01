#!/usr/bin/env python3
"""Acceptance: the promises in acceptance.md and examples.yaml, end to end. Also breaks the mechanism on purpose, rule by
rule and line by line, and checks that some promise notices."""
import copy, functools, pathlib, re, tempfile, types, unittest
import decide as D, facts as F, plants

HERE = pathlib.Path(__file__).parent
WHO = {'the developer': 'owner', 'the reviewer must answer, otherwise the developer': 'ai-clear',
       'the agents, with a line in the digest': 'report', 'the agents': 'silent'}
ROWS = [dict(zip(('id', 'product', 'what', 'then'), (c.strip() for c in line.strip('| \n').split('|'))))
        for line in (HERE / 'acceptance.md').read_text().splitlines() if re.match(r'\| [A-Z]\d\d \|', line)]
EXAMPLES = [dict(zip(('id', 'product', 'kind', 'path', 'check', 'secrets', 'then', 'what'), row))
            for row in F.yaml.safe_load((HERE / 'examples.yaml').read_text())]


SEEN = {}


class RememberingRepo(F.Repo):
    """Commits do not change, so ask git each question once: the many broken versions below reuse the answers."""
    @functools.lru_cache(maxsize=None)
    def _git(folder, *args): return F.Repo(folder).git(*args)

    @functools.lru_cache(maxsize=None)
    def _show(folder, rev, path): return F.Repo(folder).show(rev, path)

    def git(self, *args): return RememberingRepo._git(self.dir, *args)
    def show(self, rev, path): return RememberingRepo._show(self.dir, rev, path)


def setUpModule():
    global FOLDERS, _tmp
    _tmp = tempfile.TemporaryDirectory()
    FOLDERS = {product: plants.build(_tmp.name, product, [r['id'] for r in ROWS if r['product'] == product])
               for product in plants.TREES}


def tearDownModule():
    _tmp.cleanup()


def facts_of(row, module=F):
    """What the mechanism sees in this row's change. The unbroken answer is worked out once."""
    pid = row['id']
    if module is F and pid in SEEN:
        return SEEN[pid]
    found = module.extract(RememberingRepo(FOLDERS[row['product']]), 'main', pid, plants.LABELS.get(pid, []),
                           plants.SCREENS.get(pid, 0), plants.OWNER_TYPE.get(pid, ''))
    if module is F:
        SEEN[pid] = found
    return found


def example_outcomes(policy):
    return {e['id']: D.decide([F.fact(e['kind'], e['path'], '', e['check'], e['secrets'])], policy, e['product'])['outcome']
            for e in EXAMPLES}


class Acceptance(unittest.TestCase):
    def test_every_plant_has_a_row_and_every_row_a_plant(self):
        self.assertEqual(sorted(r['id'] for r in ROWS), sorted(plants.PLANTS))

    def test_every_row(self):
        policy = D.load()
        for row in ROWS:
            with self.subTest(row['id'], what=row['what']):
                result = D.decide(facts_of(row), policy, row['product'])
                self.assertEqual(result['outcome'], WHO[row['then']], result['reasons'])

    def test_every_example(self):
        got = example_outcomes(D.load())
        for e in EXAMPLES:
            with self.subTest(e['id'], what=e['what']):
                self.assertEqual(got[e['id']], e['then'])

    def test_only_the_broken_file_is_unreadable(self):
        """Facts fail closed, so an error in facts.py would hide behind `the developer decides`. Here it cannot."""
        for row in ROWS:
            unreadable = [f for f in facts_of(row) if f['kind'] == 'unreadable']
            self.assertEqual(bool(unreadable), row['id'] == 'M08', (row['id'], unreadable))


class FactProperties(unittest.TestCase):
    def kinds(self, folder, head):
        return sorted((f['kind'], f['path']) for f in F.extract(F.Repo(folder), 'main', head))

    def test_an_unrelated_file_removes_no_fact(self):
        """Hiding a change among others does not hide it."""
        for row in [r for r in ROWS if r['id'] in ('K01', 'K05', 'S01', 'S02', 'S06', 'P03', 'P07')]:
            folder = FOLDERS[row['product']]
            before = set(self.kinds(folder, row['id']))
            plants.git(folder, 'checkout', '-q', '-b', row['id'] + '-more', row['id'])
            plants.write(folder, {f'src/more{i}.ts': 'export {};\n' for i in range(30)})
            plants.git(folder, 'add', '-A'); plants.git(folder, 'commit', '-qm', 'more')
            self.assertLessEqual(before, set(self.kinds(folder, row['id'] + '-more')), row['id'])

    def test_changes_on_main_are_not_the_pull_requests(self):
        folder = FOLDERS['dim-forge']
        before = self.kinds(folder, 'K01')
        plants.git(folder, 'checkout', '-q', '-b', 'moved-main', 'main')
        plants.write(folder, {'CLAUDE.md': 'changed on main\n'})
        plants.git(folder, 'commit', '-qam', 'main moves')
        self.assertEqual(sorted((f['kind'], f['path']) for f in F.extract(F.Repo(folder), 'moved-main', 'K01')), before)

    def test_a_failure_goes_to_the_developer(self):
        found = F.extract(F.Repo(FOLDERS['dim-forge']), 'main', 'no-such-commit')
        self.assertEqual(D.decide(found, D.load(), 'dim-forge')['outcome'], 'owner')


class BrokenRules(unittest.TestCase):
    """Make each rule one level weaker, and delete each rule below `owner`. An example must notice."""
    def test_every_broken_rule_is_noticed(self):
        policy = D.load()
        good, unnoticed, n = example_outcomes(policy), [], 0
        for i, rule in enumerate(policy['rules']):
            level = D.ORDER.index(rule['outcome'])
            broken = []
            if level:
                broken.append(('weaker', [{**rule, 'outcome': D.ORDER[level - 1]}]))
            if rule['outcome'] != 'owner':
                broken.append(('deleted', []))
            for name, replacement in broken:
                n += 1
                if example_outcomes({**policy, 'rules': policy['rules'][:i] + replacement + policy['rules'][i + 1:]}) == good:
                    unnoticed.append(f'{rule["id"]} {name}')
        self.assertGreater(n, 50)
        self.assertEqual(unnoticed, [])

    def test_every_constitution_line_has_an_example(self):
        policy = D.load()
        good = example_outcomes(policy)
        for line in policy['constitution']['always_owner']:
            weaker = copy.deepcopy(policy)
            weaker['constitution']['always_owner'].remove(line)
            weaker['rules'].append(dict(id='X', outcome='silent', **{k: line[k] for k in ('fact', 'area') if k in line}))
            self.assertNotEqual(example_outcomes(weaker), good, line['id'])


BROKEN_FACTS = [   # (what is broken, text in facts.py, broken text, the acceptance row that must notice, the rule that must go missing)
    ('changed steps are not seen', "    if gone or (came and (powered or not check)):", "    if False:", 'K01', 'R52'),
    ('added steps are not seen', "    if came:\n", "    if False:\n", 'W09', 'R63'),
    ('a moved pin looks like a version', "if moved else 'workflow.action-version'", "if False else 'workflow.action-version'", 'S10', 'R48'),
    ('settings of a job are not seen', "if key not in JOB_KEYS_SEEN and", "if key == 'runs-on' and", 'S16', 'R22'),
    ('the machine is not seen', "if key in ('runs-on', 'container')", "if False", 'S11', 'R23'),
    ('settings of a workflow are not seen', "if key not in WORKFLOW_KEYS_SEEN and", "if False and", 'K12', 'R53'),
    ('the secrets flag is lost', "secrets = reads_named_secret(old, a) or reads_named_secret(new, b)", "secrets = False", 'S01', 'R21'),
    ('other spellings of secrets are not seen', "if new_text and any_secret_form(new_text)", "if False", 'S05', 'R20'),
    ('a clone of the repository is not recognised', "if word.startswith(('/', '$')) else []", "if False else []", 'S19', 'R26'),
    ('the right to write is not seen for scripts', "may_write and path.startswith('.github/')", "False", 'S19', 'R26'),
    ('the right to write is not seen for steps', "secrets or W.holds_power(new, b))", "secrets)", 'S20', 'R52'),
    ('libraries from another address are not seen', "for name in W.moved_dependencies(old_text, new_text)]", "for name in ()]", 'S23', 'R46'),
    ('scripts that npm starts by itself are not seen', "RUNS_BY_ITSELF.match(k))", "False)", 'S24', 'R43'),
    ('frequent schedules are not seen', "> FREQUENT_RUNS]", "> 10 ** 9]", 'P10', 'R29'),
    ('new secrets are not seen', "(r'new secret reference', 'workflow.secret-added')", "(r'new secret reference', 'workflow.changed')", 'S03', 'C4'),
    ('wider permissions are not seen', "(r'wider permissions', 'workflow.permissions-wider')", "(r'wider permissions', 'workflow.changed')", 'S06', 'C5'),
    ('triggers are not seen', "(r'triggers changed', 'workflow.trigger-changed')", "(r'triggers changed', 'workflow.changed')", 'S07', 'R13'),
    ('any trigger counts as "by hand"', "set(after) - set(before) != {'workflow_dispatch'}", "False", 'S07', 'R13'),
    ('any removed job counts as renamed', "and W.dump(new_jobs[other]) == W.dump(old_jobs[jid])", "", 'K17', 'C12'),
    ('scripts that workflows run are not seen', "    if who and posixpath.basename(path)", "    if False and posixpath.basename(path)", 'S02', 'R42'),
    ('files that scripts read are not seen', "if path.endswith(SCRIPT):", "if False:", 'K06', 'R43'),
    ('package scripts are not seen', "if who and changed:", "if False:", 'K03', 'R43'),
    ('new libraries are not seen', "for name in W.new_dependencies(old_text, new_text)]", "for name in ()]", 'P07', 'R46'),
    ('test configuration is not seen', "if CHECK_CONFIG.search(path):", "if False:", 'K04', 'R44'),
    ('deleted tests are not seen', "if status == 'D' and TEST_FILE.search(path):", "if False:", 'K13', 'R45'),
    ('destructive SQL is not seen', "if path.endswith('.sql')", "if False", 'P04', 'R25'),
    ('local actions are not read', "if path.startswith('.github/actions/')", "if False", 'S12', 'R27'),
    ('new screens are not seen', "if status == 'A' and SCREEN_FILE.match(path)", "if False", 'P06', 'R28'),
    ('large changes are not seen', "if lines > LARGE_CHANGE:", "if False:", 'P08', 'R47'),
    ('gate labels are not seen', "if l.startswith('gate:')]", "if False]", 'M10', 'C2'),
    ('changed screens are not seen', "    if screens_changed:\n", "    if False:\n", 'P11', 'C1'),
    ("the reviewer's owner type is lost", "    if ai_owner_type:", "    if False:", 'P13', 'C10'),
    ("an answer without their signature is taken", "    if tampered:\n", "    if False:\n", 'M13', 'C13'),
    ('any workflow edit counts as a new version', "versions = bool(found) and all(", "versions = True or all(", 'M02', 'C3'),
    ('an unreadable file is skipped', "out.append(fact('unreadable', path, f'{type(e).__name__}: {e}'[:200]))", "pass", 'M08', 'C11'),
    ('deleted files are skipped', "for status, path in zip(parts[::2], parts[1::2]):", "for status, path in [x for x in zip(parts[::2], parts[1::2]) if x[0] != 'D']:", 'M04', 'C3'),
]


class BrokenFacts(unittest.TestCase):
    """Break facts.py one line at a time. The acceptance row named beside it must lose the rule that decided it."""
    def test_every_broken_fact_is_noticed(self):
        source, policy = (HERE / 'facts.py').read_text(), D.load()
        rows = {r['id']: r for r in ROWS}

        def rules(case, module):
            return {x['rule'] for x in D.decide(facts_of(rows[case], module), policy, rows[case]['product'])['reasons']}
        for what, good, bad, case, rule in BROKEN_FACTS:
            with self.subTest(what):
                self.assertEqual(source.count(good), 1, 'facts.py changed: update BROKEN_FACTS')
                module = types.ModuleType('broken')
                module.__file__ = str(HERE / 'facts.py')
                exec(compile(source.replace(good, bad), 'broken-facts.py', 'exec'), module.__dict__)
                module.Repo = RememberingRepo
                self.assertIn(rule, rules(case, F))
                self.assertNotIn(rule, rules(case, module))


if __name__ == '__main__':
    unittest.main()
