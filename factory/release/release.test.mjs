import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { entries, nextVersions, release } from './release.mjs';

const HEAD = '# Changelog\n\nWhat changed.\n';
const ONE = '\n## 0.1.0 (2027-01-10)\n\n- First version.\n';
const only = ['CHANGELOG.md'];
const add = (v, notes = '- Something.') => `${HEAD}\n## ${v} (2027-02-01)\n\n${notes}\n${ONE}`;

test('reads versions, dates and notes, newest first', () => {
  assert.deepEqual(entries(HEAD), []);
  assert.deepEqual(entries(add('0.2.0')), [
    { version: '0.2.0', date: '2027-02-01', notes: '- Something.' }, { version: '0.1.0', date: '2027-01-10', notes: '- First version.' }]);
});

test('refuses a heading it would have to guess at', () => {
  for (const bad of ['v0.2.0 (2027-02-01)', '0.2 (2027-02-01)', '0.2.0', '0.02.0 (2027-02-01)', 'Unreleased']) {
    assert.throws(() => entries(`## ${bad}\n`), /must read like/, bad);
  }
});

test('numbers to the right go back to zero', () => {
  assert.deepEqual(nextVersions('1.4.2'), { patch: '1.4.3', minor: '1.5.0', major: '2.0.0' });
});

test('accepts exactly the three versions that may follow', () => {
  for (const [v, kind] of [['0.1.1', 'patch'], ['0.2.0', 'minor'], ['1.0.0', 'major']]) assert.equal(release(HEAD + ONE, add(v), only).kind, kind);
  for (const v of ['0.1.0', '0.0.9', '0.1.2', '0.3.0', '0.2.1', '2.0.0']) assert.throws(() => release(HEAD + ONE, add(v), only), /comes 0\.1\.1/, v);
});

test('the first release follows 0.0.0', () => {
  assert.equal(release('', HEAD + ONE, only).version, '0.1.0');
  assert.throws(() => release(HEAD, HEAD + ONE.replace('0.1.0', '0.5.0'), only), /After 0\.0\.0/);
});

test('a change without a new entry is not a release', () => assert.equal(release(HEAD + ONE, `New intro\n${ONE}`, ['a.ts', ...only]), null));

test('refuses other files, empty notes, two versions, and a changed past', () => {
  assert.throws(() => release(HEAD + ONE, add('0.2.0'), [...only, 'src/a.ts']), /src\/a\.ts/);
  assert.throws(() => release(HEAD + ONE, add('0.2.0', ''), only), /no notes/);
  assert.throws(() => release(HEAD, add('0.2.0'), only), /one version/);
  assert.throws(() => release(HEAD + ONE, HEAD + ONE.replace('First', 'Best'), only), /changed or gone/);
  assert.throws(() => release(HEAD + ONE, HEAD, only), /changed or gone/);
});

test('the command judges a branch in a real repository', () => {
  const cwd = mkdtempSync(join(tmpdir(), 'release-'));
  const git = (...a) => execFileSync('git', ['-c', 'user.name=t', '-c', 'user.email=t@t', ...a], { cwd, encoding: 'utf8' });
  const run = (...a) => spawnSync('node', [join(import.meta.dirname, 'release.mjs'), ...a], { cwd, encoding: 'utf8' });
  const commit = (file, text) => { writeFileSync(join(cwd, file), text); git('add', '.'); git('commit', '-qm', 'x'); };
  git('init', '-qb', 'main');
  commit('a.txt', '1');
  commit('CHANGELOG.md', HEAD + ONE);
  git('checkout', '-qb', 'branch');
  commit('CHANGELOG.md', add('0.1.1'));
  assert.match(run('main').stdout, /Release 0\.1\.1 \(patch, after 0\.1\.0\)/);
  commit('a.txt', '2');
  const bad = run('main');
  assert.equal(bad.status, 1);
  assert.match(bad.stderr, /a\.txt/);
});
