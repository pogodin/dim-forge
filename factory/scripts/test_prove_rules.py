"""Tests for .github/ai-review/prove_rules.py: the proof that a rule change still sends Sergey what is his.

Run: python3 -m unittest discover -s factory/scripts -p 'test_*.py'
The candidate runs without the container here (--sandbox none); CI runs it in Docker.
"""
import importlib.util, json, os, pathlib, subprocess, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('prove_rules', ROOT / '.github/ai-review/prove_rules.py')
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
ESCALATE = (ROOT / '.github/ai-review/escalate.py').read_text()
TRUST = ROOT / '.github/ai-review/trust-core.txt'


def git(d, *a):
    return subprocess.run(['git', '-C', d, *a], check=True, capture_output=True, text=True).stdout.strip()


class Prove(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.repo = os.path.join(self.tmp, 'app')
        os.makedirs(self.repo)
        git(self.repo, 'init', '-q', '-b', 'main'); git(self.repo, 'config', 'user.email', 't@t'); git(self.repo, 'config', 'user.name', 't')
        pathlib.Path(self.repo, 'a.txt').write_text('a\n')
        git(self.repo, 'add', '-A'); git(self.repo, 'commit', '-qm', 'base')
        pathlib.Path(self.repo, 'docs/decisions').mkdir(parents=True)
        pathlib.Path(self.repo, 'docs/decisions/0001-x.md').write_text('# X\n')
        git(self.repo, 'add', '-A'); git(self.repo, 'commit', '-qm', 'decision')
        head = git(self.repo, 'rev-parse', 'HEAD')
        self.corpus = os.path.join(self.tmp, 'corpus.json')
        self.write_corpus([dict(repo='app', pr=1, base=head + '^', head=head, labels=[], ai_kind='')])

    def write_corpus(self, cases):
        pathlib.Path(self.corpus).write_text(json.dumps(dict(cases=cases)))

    def candidate(self, text):
        p = os.path.join(self.tmp, 'candidate.py')
        pathlib.Path(p).write_text(text)
        return p

    def prove(self, text, repos=None):
        return P.prove(self.candidate(text), self.corpus, TRUST, repos or {'app': self.repo}, sandbox='none')

    def test_todays_rules_pass(self):
        out = self.prove(ESCALATE)
        self.assertTrue(out['passed'], out)
        self.assertEqual((out['cases'], out['invariants']), (1, len(P.INVARIANTS)))

    def test_a_rule_that_drops_a_past_decision_fails(self):
        out = self.prove(ESCALATE.replace("other.append(f'{path}: records a decision')", 'pass'))
        self.assertFalse(out['passed'])
        self.assertTrue(any('app#1' in f for f in out['failures']), out)
        self.assertTrue(any('invariant: decision record' in f for f in out['failures']), out)

    def test_a_rule_that_drops_an_invariant_fails(self):
        out = self.prove(ESCALATE.replace("gains.append(f'{path}: triggers changed')", 'pass'))
        self.assertFalse(out['passed'])
        self.assertTrue(any('invariant: new trigger type' in f for f in out['failures']), out)

    def test_a_candidate_that_crashes_or_lies_about_nothing_fails(self):
        self.assertFalse(self.prove('raise SystemExit(3)\n')['passed'])
        self.assertFalse(self.prove('print("{}")\n')['passed'])

    def test_a_case_whose_commits_are_gone_fails(self):
        self.write_corpus([dict(repo='app', pr=2, base='0' * 40, head='1' * 40, labels=[], ai_kind='')])
        out = self.prove(ESCALATE)
        self.assertFalse(out['passed'])
        self.assertTrue(any('not available' in f for f in out['failures']), out)

    def test_a_repository_that_is_not_here_is_reported(self):
        self.write_corpus([dict(repo='other', pr=3, base='a', head='b', labels=[], ai_kind='')])
        out = self.prove(ESCALATE)
        self.assertTrue(out['passed'], out)   # the invariants still ran
        self.assertEqual(out['skipped'], ['other#3: repository not available here'])

    def test_the_committed_corpus_is_well_formed(self):
        cases = json.loads((ROOT / '.github/ai-review/escalation-corpus.json').read_text())['cases']
        self.assertGreaterEqual(len(cases), 40)
        for c in cases:
            self.assertTrue({'repo', 'pr', 'base', 'head', 'labels'} <= set(c), c)


if __name__ == '__main__':
    unittest.main()
