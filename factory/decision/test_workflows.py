#!/usr/bin/env python3
"""workflows.py: which differences between two versions of a workflow count as more power or a weaker check. What each of
them leads to is in the acceptance table; here are the fine points of permissions, actions and schedules."""
import unittest
import workflows as W

CHECK = '''name: ci
on: { pull_request: {} }
permissions: { contents: read }
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
      - run: npm test
'''
NIGHTLY = '''name: nightly
on: { schedule: [{ cron: "0 3 * * *" }] }
permissions: { contents: read }
jobs:
  digest:
    runs-on: ubuntu-latest
    steps:
      - run: echo hi
'''


class Compare(unittest.TestCase):
    def seen(self, old, *swaps):
        new = old
        for a, b in swaps:
            self.assertIn(a, new)
            new = new.replace(a, b)
        gains, weak, notes = W.compare_workflow('x.yml', old, new)
        return ' '.join(gains + weak), ' '.join(notes)

    def test_removed_permissions_count_as_all(self):
        self.assertIn('wider permissions', self.seen(CHECK, ('permissions: { contents: read }\n', ''))[0])

    def test_an_action_of_github_is_not_somebody_elses(self):
        self.assertEqual(self.seen(CHECK, ('- run: npm test', '- uses: actions/cache@v4\n      - run: npm test'))[0], '')
        self.assertIn('third-party action someone/tool', self.seen(CHECK, ('- run: npm test', '- uses: someone/tool@v1\n      - run: npm test'))[0])

    def test_a_condition_on_a_scheduled_job_weakens_no_check(self):
        self.assertEqual(self.seen(NIGHTLY, ('  digest:\n', "  digest:\n    if: vars.OFF != 'on'\n"))[0], '')

    def test_a_schedule_may_move_but_not_run_more_often(self):
        bad, notes = self.seen(NIGHTLY, ('0 3 * * *', '17 8 * * *'))
        self.assertEqual(bad, ''); self.assertIn('schedule moved', notes)
        self.assertIn('triggers changed', self.seen(NIGHTLY, ('0 3 * * *', '*/10 * * * *'))[0])
        self.assertIn('triggers changed', self.seen(NIGHTLY, ('[{ cron: "0 3 * * *" }]', '[{ cron: "0 3 * * *" }, { cron: "0 4 * * *" }]'))[0])
        self.assertIn('triggers changed', self.seen(NIGHTLY, ('0 3 * * *', 'every day'))[0])

    def test_a_condition_on_the_schedule_must_follow_it(self):
        old = NIGHTLY.replace('  digest:\n', "  digest:\n    if: github.event.schedule == '0 3 * * *'\n")
        self.assertIn('triggers changed', self.seen(old, ('cron: "0 3 * * *"', 'cron: "17 8 * * *"'))[0])   # the job would never run
        self.assertEqual(self.seen(old, ('0 3 * * *', '17 8 * * *'))[0], '')

    def test_runs_per_year(self):
        for cron, runs in (('0 3 * * *', 365), ('0 0 1 1 *', 1), ('*/30 * * * *', 365 * 48), ('0 0 1 * 1', 61), ('60 * * * *', None), ('x', None)):
            self.assertEqual(W.runs_per_year(cron), runs, cron)


if __name__ == '__main__':
    unittest.main()
