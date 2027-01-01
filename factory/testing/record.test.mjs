import assert from 'node:assert/strict';
import { test } from 'node:test';
import { captionsOf, readingMs, timeline, translate } from './record.mjs';

test('finds the captions of a demo', () => {
  assert.deepEqual(captionsOf(['launchApp', { caption: 'Hello' }, { tapOn: 'Save' }, { caption: 'Done' }]), ['Hello', 'Done']);
});

test('a translation must be complete', () => {
  assert.deepEqual(translate(['Hello'], undefined), { Hello: 'Hello' });
  assert.deepEqual(translate(['Hello'], { Hello: 'Привет' }), { Hello: 'Привет' });
  assert.throws(() => translate(['Hello', 'Done'], { Hello: 'Привет' }), /"Done"/);
});

test('each picture stays until the next one, the last until the end', () => {
  assert.equal(timeline([{ at: 10, file: 'a' }, { at: 12.5, file: 'b' }], 13), "file 'a'\nduration 2.5000\nfile 'b'\nduration 0.5000\nfile 'b'\n");
});

test('a long caption stays longer, a short one is never a flash', () => {
  assert.ok(readingMs('Hi') >= 1500);
  assert.ok(readingMs('x'.repeat(60)) > readingMs('x'.repeat(30)));
});
