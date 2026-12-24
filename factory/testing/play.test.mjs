import assert from 'node:assert/strict';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { fill, readFlow, selector } from './play.mjs';

test('reads settings and steps, and refuses a file without both', () => {
  const file = join(mkdtempSync(join(tmpdir(), 'flow-')), 'a-flow.yaml');
  writeFileSync(file, 'appId: x\n---\n- launchApp\n- tapOn: Save\n');
  assert.deepEqual(readFlow(file).steps, ['launchApp', { tapOn: 'Save' }]);
  assert.equal(readFlow(file).name, 'a-flow');
  writeFileSync(file, '- launchApp\n');
  assert.throws(() => readFlow(file), /expected settings/);
});

test('fills variables and refuses one without a value', () => {
  assert.deepEqual(fill({ id: 'template-${NAME}' }, { NAME: 'Legs' }), { id: 'template-Legs' });
  assert.throws(() => fill('${NAME}', {}), /NAME/);
});

test('refuses a selector it would have to guess at', () => {
  assert.deepEqual(selector('Save'), { text: 'Save' });
  assert.throws(() => selector({ id: 'x', index: 1 }), /unsupported/);
});
