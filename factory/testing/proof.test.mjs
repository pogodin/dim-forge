import assert from 'node:assert/strict';
import { existsSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { casesIn, exec, problems, rulesIn, unplayable, unseen } from './proof.mjs';

const rules = rulesIn('- **AA-1 (Must)** One. **AA-2 (Must)** Two.\n- **AA-3 (Should)** Three.');
const repo = { exists: (f) => f === 'a.test.ts', text: () => "it('works', () => {})", flows: [], named: new Map() };
const good = `
AA-1:
  - { case: One works., level: unit, check: a.test.ts, test: works, break: { file: src/a.ts, find: x, replace: "" } }
AA-2:
  - { case: Two rings., level: manual, reason: needs ears }`;
const check = (yaml, more = {}) => problems(rules, casesIn(yaml), { ...repo, ...more }).join('\n');

test('accepts a complete map', () => assert.equal(check(good), ''));

for (const [what, yaml, message] of [
  ['a Must rule without a case', good.replace('AA-2', 'AA-3'), 'AA-2 (Must) has no case'],
  ['an unknown rule', good.replace('AA-2', 'AA-9'), 'no such rule'],
  ['a test that does not exist', good.replace('test: works', 'test: sleeps'), 'has no test named'],
  ['a missing break', good.replace(/, break: \{.*?\}/, ''), 'needs a break'],
  ['a break in a test', good.replace('src/a.ts', 'src/a.test.ts'), 'changes the app, not a test'],
  ['a break outside the code', good.replace('src/a.ts', 'scripts/a.ts'), 'changes the app, not a test'],
  ['a manual check without a reason', good.replace(', reason: needs ears', ''), 'needs a "reason"'],
]) test(`refuses ${what}`, () => assert.ok(check(yaml).includes(message), check(yaml)));

test('accepts a break in a second program of the product', () => assert.equal(check(good.replace('src/a.ts', 'worker/src/a.ts')), ''));
test('refuses a flow that proves nothing', () => assert.match(check(good, { flows: ['b.yaml'] }), /b\.yaml proves no case/));
test('refuses a test that names an unknown rule', () => assert.match(check(good, { named: new Map([['ZZ-1', ['b.test.ts']]]) }), /ZZ-1 is named by/));

test('a Must rule proven only by calculations needs a screen, or a reason', () => {
  const why = 'the server does it and no screen shows it';
  const see = (yaml, off = {}) => unseen(rules, casesIn(yaml), off).join('\n');
  assert.match(see(good), /^AA-1 \(Must\) is proven only by calculations.*$/);   // AA-2 is manual, AA-3 only a Should
  assert.equal(see(good, { 'AA-1': why }), '');
  assert.equal(see(good.replace('a.test.ts', 'a.test.tsx')), '');
  assert.equal(see(good.replace('level: unit', 'level: flow')), '');
  assert.match(see(good.replace('level: unit', 'level: flow'), { 'AA-1': why }), /remove it there/);
  assert.match(see(good, { 'AA-1': 'no' }), /does not say why/);
  assert.match(see(good, { 'AA-1': why, 'ZZ-1': why }), /ZZ-1, which is not a rule/);
});

test('refuses flows that the browser player cannot play', () => {
  const flow = (name, ...steps) => ({ name, steps });
  const why = 'the test needs the hardware back button';
  assert.deepEqual(unplayable([flow('a', 'launchApp', { tapOn: 'Save' }), flow('b', 'swipe')], { b: why }), []);
  assert.match(unplayable([flow('b', { swipe: 'up' })], {}).join(), /b uses the step "swipe"/);
  assert.match(unplayable([flow('b')], {}).join(), /b has no steps/);
  assert.match(unplayable([], { b: why }).join(), /lists b, which does not exist/);
  assert.match(unplayable([flow('b', 'swipe')], { b: 'phone' }).join(), /does not say why/);
});

test('stops a run that never ends, with everything it started', async () => {
  const late = join(mkdtempSync(join(tmpdir(), 'exec-')), 'late');
  const { code, out } = await exec('bash', ['-c', `(sleep 1; touch '${late}') & wait`], '.', {}, 300);
  assert.equal(code, null);
  assert.match(out, /did not finish in 0\.3 s/);
  await new Promise((r) => setTimeout(r, 1500));
  assert.equal(existsSync(late), false); // the child was stopped too
});
