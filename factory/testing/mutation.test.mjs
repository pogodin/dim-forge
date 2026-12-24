import assert from 'node:assert/strict';
import test from 'node:test';
import { issue } from './mutation.mjs';
import { failures } from './random-failures.mjs';

const mutants = (...s) => ({ mutants: s.map((status) => ({ status })) });
const report = { files: { 'a.ts': mutants('Killed', 'Timeout', 'Killed'), 'b.ts': mutants('Survived', 'NoCoverage', 'Killed', 'Ignored', 'CompileError') } };

test('the score counts what was noticed; changes that could not run are left out', () => {
  const { title, body, below } = issue(report, 60, 'app', 'today');
  assert.equal(title, 'Mutation score: app, today: 66.6% (4 of 6), floor 60%');
  assert.equal(below, false);
  assert.ok(body.indexOf('b.ts') < body.indexOf('a.ts'), 'most gaps first');
});
test('below the floor, or without a result, it is a problem', () => {
  assert.equal(issue(report, 66.7, 'app', 'today').below, true);
  assert.equal(issue(null, 60, 'app', 'today').below, true);
  assert.match(issue({ files: {} }, 60, 'app', 'today').title, /did not run/);
});
test('failed random tests are named, at most five, on one line each', () => {
  const t = (n) => ({ status: 'failed', fullName: `seed ${n}`, failureMessages: ['a\nb `x` @me'] });
  const text = failures({ testResults: [{ assertionResults: [{ status: 'passed', fullName: 'ok' }, t(1), t(2), t(3)] }, { assertionResults: [t(4), t(5), t(6)] }] });
  assert.match(text, /^6 failed:/);
  assert.match(text, /- `seed 1`: `a b 'x' 'me`/);
  assert.match(text, /and 1 more$/);
  assert.equal(failures({}), '');
});
