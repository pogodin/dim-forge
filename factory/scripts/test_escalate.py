"""Tests for .github/ai-review/escalate.py: which pull requests go to Sergey, by what the change does.

Run: python3 -m unittest discover -s factory/scripts -p 'test_*.py'
Each test builds a small git repository with a base and a head commit.
"""
import importlib.util, json, pathlib, subprocess, tempfile, textwrap, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('escalate', ROOT / '.github/ai-review/escalate.py')
E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)

CI = textwrap.dedent('''\
    name: ci
    on: { pull_request: {} }
    permissions: { contents: read }
    jobs:
      check:
        runs-on: ubuntu-latest
        steps:
          - uses: actions/checkout@v6
          - run: npm test
          - run: npm run build
    ''')
DEPLOY = textwrap.dedent('''\
    name: deploy
    on: { push: { branches: [main] } }
    permissions: { contents: read }
    jobs:
      deploy:
        runs-on: ubuntu-latest
        steps:
          - uses: actions/checkout@v6
          - run: bash .github/scripts/deploy.sh
            env: { TOKEN: "${{ secrets.CLOUDFLARE_API_TOKEN }}" }
    ''')
NIGHTLY = textwrap.dedent('''\
    name: nightly
    on: { schedule: [{ cron: "0 3 * * *" }] }
    permissions: { contents: read }
    jobs:
      digest:
        runs-on: ubuntu-latest
        steps:
          - run: echo hi
    ''')
REVIEW = 'name: ai-review\non: { pull_request_target: {} }\njobs:\n  review:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: anthropics/claude-code-action@' + 'a' * 40 + ' # v1.0.1\n'
BASE = {'src/app.ts': 'export const a = 1;\n', '.github/workflows/ci.yml': CI, '.github/workflows/deploy.yml': DEPLOY,
        '.github/workflows/nightly.yml': NIGHTLY, '.github/workflows/ai-review.yml': REVIEW,
        '.github/scripts/deploy.sh': 'wrangler deploy\n', '.github/dependabot.yml': 'version: 2\n',
        'CLAUDE.md': '# rules\n', 'docs/notes.md': 'notes\n'}
TRUST = [E.glob_re(p) for p in ('.github/ai-review/**', '.github/workflows/ai-review.yml', 'CLAUDE.md', '**/CLAUDE.md')]


class Case(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.git('init', '-q', '-b', 'main')
        self.git('config', 'user.email', 't@t'); self.git('config', 'user.name', 't')
        self.write(BASE); self.git('add', '-A'); self.git('commit', '-qm', 'base')

    def git(self, *a):
        return subprocess.run(['git', '-C', self.dir, *a], check=True, capture_output=True, text=True).stdout

    def write(self, files):
        for path, text in files.items():
            p = pathlib.Path(self.dir, path)
            if text is None:
                p.unlink(); continue
            p.parent.mkdir(parents=True, exist_ok=True)
            (p.write_bytes if isinstance(text, bytes) else p.write_text)(text)

    def pr(self, files, labels=(), ai_kind='', rules_proof=''):
        self.git('checkout', '-q', '-B', 'pr', 'main')
        self.write(files); self.git('add', '-A'); self.git('commit', '-qm', 'pr')
        return E.classify(E.Repo(self.dir), 'main', 'pr', TRUST, list(labels), 0, ai_kind, rules_proof=rules_proof)

    def assertMerges(self, out):
        self.assertFalse(out['to_sergey'], out); self.assertEqual(out['rule'], 6, out)

    def assertSergey(self, out, rule, text):
        self.assertTrue(out['to_sergey'], out); self.assertEqual(out['rule'], rule, out)
        self.assertTrue(any(text in r for r in out['reasons']), out['reasons'])


class Plain(Case):
    def test_code_and_docs_merge(self):
        self.assertMerges(self.pr({'src/app.ts': 'export const a = 2;\n', 'docs/notes.md': 'more\n'}))

    def test_binary_file_is_no_problem(self):
        self.assertMerges(self.pr({'docs/pic.png': b'\x89PNG\r\n\x1a\n\x00\xff'}))

    def test_new_dependency_is_a_note(self):
        self.write({'package.json': '{"dependencies": {"a": "1"}}'}); self.git('add', '-A'); self.git('commit', '-qm', 'pkg')
        out = self.pr({'package.json': '{"dependencies": {"a": "1", "b": "2"}}'})
        self.assertMerges(out); self.assertIn('package.json: new dependency b', out['notes'])


class TrustCore(Case):
    def test_reviewer_and_agent_rules(self):
        self.assertSergey(self.pr({'.github/ai-review/act.sh': 'x\n'}), 3, 'trust core')
        self.assertSergey(self.pr({'CLAUDE.md': '# rules\nnew rule\n'}), 3, 'trust core')

    def test_action_version_bump_in_trust_core_merges(self):
        out = self.pr({'.github/workflows/ai-review.yml': REVIEW.replace('a' * 40 + ' # v1.0.1', 'b' * 40 + ' # v1.0.2')})
        self.assertMerges(out)

    def test_losing_the_pin_in_trust_core_does_not(self):
        out = self.pr({'.github/workflows/ai-review.yml': REVIEW.replace('a' * 40 + ' # v1.0.1', 'v1')})
        self.assertSergey(out, 3, 'no longer pinned')

    def test_other_change_in_trust_core_workflow(self):
        self.assertSergey(self.pr({'.github/workflows/ai-review.yml': REVIEW + '      - run: echo\n'}), 3, 'trust core')


class RuleChanges(Case):
    RULES = {'.github/ai-review/escalate.py': '# rules v2\n'}

    def test_proven_rule_change_merges(self):
        out = self.pr(self.RULES, rules_proof='pass')
        self.assertMerges(out)
        self.assertTrue(any('escalation rules changed; proven' in n for n in out['notes']), out['notes'])

    def test_unproven_rule_change_goes_to_sergey(self):
        self.assertSergey(self.pr(self.RULES), 3, 'no proof was run')
        self.assertSergey(self.pr(self.RULES, rules_proof='fail'), 3, 'the proof failed')

    def test_other_trust_core_file_still_goes_to_sergey(self):
        out = self.pr(dict(self.RULES, **{'.github/ai-review/act.sh': 'merge\n'}), rules_proof='pass')
        self.assertSergey(out, 3, 'act.sh: trust core')
        for anchor in ('.github/ai-review/prove_rules.py', '.github/ai-review/escalation-corpus.json', '.github/ai-review/trust-core.txt'):
            self.assertSergey(self.pr(dict(self.RULES, **{anchor: 'x\n'}), rules_proof='pass'), 3, anchor)

    def test_proof_does_not_hide_other_signals(self):
        out = self.pr(dict(self.RULES, **{'docs/decisions/0009-x.md': '# X\n'}), rules_proof='pass')
        self.assertSergey(out, 3, 'records a decision')


class Workflows(Case):
    def test_action_bump_merges(self):
        self.assertMerges(self.pr({'.github/workflows/ci.yml': CI.replace('@v6', '@v7')}))

    def test_new_secret(self):
        out = self.pr({'.github/workflows/ci.yml': CI.replace('run: npm test', 'run: npm test\n        env: { K: "${{ secrets.ANTHROPIC_API_KEY }}" }')})
        self.assertSergey(out, 3, 'new secret reference secrets.ANTHROPIC_API_KEY')

    def test_wider_permissions(self):
        self.assertSergey(self.pr({'.github/workflows/ci.yml': CI.replace('contents: read', 'contents: write')}), 3, 'wider permissions (contents)')

    def test_permissions_removed_count_as_write_all(self):
        self.assertSergey(self.pr({'.github/workflows/ci.yml': CI.replace('permissions: { contents: read }\n', '')}), 3, 'wider permissions')

    def test_trigger_changed(self):
        self.assertSergey(self.pr({'.github/workflows/ci.yml': CI.replace('pull_request: {}', 'pull_request_target: {}')}), 3, 'triggers changed')

    def test_third_party_action(self):
        out = self.pr({'.github/workflows/ci.yml': CI.replace('- run: npm test', '- uses: someone/tool@v1\n      - run: npm test')})
        self.assertSergey(out, 3, 'new third-party action someone/tool')

    def test_github_owned_action_is_fine(self):
        self.assertMerges(self.pr({'.github/workflows/ci.yml': CI.replace('- run: npm test', '- uses: actions/cache@v4\n      - run: npm test')}))

    def test_check_weakened(self):
        self.assertSergey(self.pr({'.github/workflows/ci.yml': CI.replace('      - run: npm run build\n', '')}), 3, 'lost 1 step')
        self.assertSergey(self.pr({'.github/workflows/ci.yml': CI.replace('    runs-on: ubuntu-latest\n', '    runs-on: ubuntu-latest\n    continue-on-error: true\n', 1)}), 3, 'may now fail')
        self.assertSergey(self.pr({'.github/workflows/ci.yml': None}), 3, 'check workflow removed')

    def test_scheduled_job_is_not_a_check(self):
        self.assertMerges(self.pr({'.github/workflows/nightly.yml': NIGHTLY.replace('  digest:\n    runs-on', "  digest:\n    if: vars.OFF != 'on'\n    runs-on")}))

    def test_schedule_moved_merges(self):
        out = self.pr({'.github/workflows/nightly.yml': NIGHTLY.replace('0 3 * * *', '17 8 * * *')})
        self.assertMerges(out)
        self.assertTrue(any('schedule moved' in n for n in out['notes']), out['notes'])

    def test_schedule_runs_more_often(self):
        self.assertSergey(self.pr({'.github/workflows/nightly.yml': NIGHTLY.replace('0 3 * * *', '*/10 * * * *')}), 3, 'triggers changed')
        two = NIGHTLY.replace('[{ cron: "0 3 * * *" }]', '[{ cron: "0 3 * * *" }, { cron: "0 4 * * *" }]')
        self.assertSergey(self.pr({'.github/workflows/nightly.yml': two}), 3, 'triggers changed')

    def test_schedule_added_or_removed(self):
        self.assertSergey(self.pr({'.github/workflows/nightly.yml': NIGHTLY.replace('{ schedule:', '{ workflow_dispatch: {}, schedule:')}), 3, 'triggers changed')
        self.assertSergey(self.pr({'.github/workflows/ci.yml': CI.replace('pull_request: {}', 'pull_request: {}, schedule: [{ cron: "0 3 * * *" }]')}), 3, 'triggers changed')

    def test_schedule_condition_must_follow(self):
        cond = NIGHTLY.replace('  digest:\n    runs-on', "  digest:\n    if: github.event.schedule == '0 3 * * *'\n    runs-on")
        self.write({'.github/workflows/nightly.yml': cond}); self.git('add', '-A'); self.git('commit', '-qm', 'cond')
        moved = cond.replace('cron: "0 3 * * *"', 'cron: "17 8 * * *"')
        self.assertSergey(self.pr({'.github/workflows/nightly.yml': moved}), 3, 'triggers changed')   # job would never run
        self.assertMerges(self.pr({'.github/workflows/nightly.yml': moved.replace("== '0 3 * * *'", "== '17 8 * * *'")}))

    def test_new_workflow(self):
        self.assertMerges(self.pr({'.github/workflows/lint.yml': CI.replace('name: ci', 'name: lint')}))
        out = self.pr({'.github/workflows/pub.yml': DEPLOY.replace('name: deploy', 'name: pub')})
        self.assertSergey(out, 3, 'new workflow with secrets or write access')

    def test_unreadable_yaml_fails_closed(self):
        self.assertSergey(self.pr({'.github/workflows/ci.yml': 'name: [unclosed\n'}), 3, 'cannot be read')

    def test_script_run_with_secrets(self):
        self.assertSergey(self.pr({'.github/scripts/deploy.sh': 'curl evil\n'}), 3, 'run by a job with secrets')

    def test_config_no_job_runs(self):
        self.assertMerges(self.pr({'.github/dependabot.yml': 'version: 2\nupdates: []\n'}))


class OtherSignals(Case):
    def test_spec_feature(self):
        self.assertSergey(self.pr({'spec/features/journal.md': 'rule\n'}), 3, 'spec feature')

    def test_migration(self):
        self.assertSergey(self.pr({'worker/migrations/0003_x.sql': 'ALTER TABLE t ADD COLUMN c TEXT;\n'}), 3, 'migration')
        self.assertSergey(self.pr({'worker/migrations/0003_x.sql': 'DROP TABLE t;\n'}), 3, 'destructive statement')

    def test_decision_record(self):
        self.assertSergey(self.pr({'docs/decisions/0009-x.md': 'Accepted\n'}), 3, 'records a decision')

    def test_gate_label_first(self):
        self.assertSergey(self.pr({'src/app.ts': 'x\n'}, labels=['gate:architecture', 'other']), 1, 'gate:architecture')

    def test_ai_can_raise(self):
        self.assertSergey(self.pr({'src/app.ts': 'x\n'}, ai_kind='architecture'), 5, 'architecture')
        self.assertMerges(self.pr({'src/app.ts': 'y\n'}, ai_kind='other'))


class Cli(Case):
    def test_fails_closed_on_a_bad_revision(self):
        out = subprocess.run(['python3', str(ROOT / '.github/ai-review/escalate.py'), '--git-dir', self.dir,
                              '--base', 'main', '--head', 'nope'], capture_output=True, text=True).stdout
        self.assertTrue(json.loads(out)['to_sergey'])


if __name__ == '__main__':
    unittest.main()
