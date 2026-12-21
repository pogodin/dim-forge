import { describe, expect, it } from 'vitest';
import md from '../../docs/design/factory-operating-model.md?raw';
import { extractDiagrams, TITLES } from './diagrams';

describe('extractDiagrams', () => {
  it('takes only diagrams tagged for the map', () => {
    const md = [
      '# Doc', '<!-- map: first -->', '```mermaid', 'flowchart LR', '  A --> B', '```',
      'text', '```mermaid', 'flowchart LR', '  X --> Y', '```',
      '<!-- map: not-a-diagram -->', '```ts', 'const a = 1;', '```',
    ].join('\n');
    expect(extractDiagrams(md)).toEqual([{ id: 'first', code: 'flowchart LR\n  A --> B' }]);
  });
  it('handles Windows line endings', () => {
    expect(extractDiagrams('<!-- map: t -->\r\n```mermaid\r\nflowchart LR\r\n```')).toEqual([{ id: 't', code: 'flowchart LR' }]);
  });
  it('returns nothing for a document without diagrams', () => {
    expect(extractDiagrams('# Empty')).toEqual([]);
  });
});

describe('factory operating model', () => {
  it('has every diagram tagged for the map', () => {
    const all = md.match(/```mermaid/g)?.length ?? 0;
    expect(all).toBeGreaterThan(0);
    expect(extractDiagrams(md)).toHaveLength(all);
  });
  it('has a Russian title for every diagram, and unique ids', () => {
    const ids = extractDiagrams(md).map((d) => d.id);
    expect(new Set(ids).size).toBe(ids.length);
    expect(ids.filter((id) => !TITLES[id])).toEqual([]);
  });
});
