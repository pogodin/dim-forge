import { describe, expect, it } from 'vitest';
import md from '../../docs/design/factory-operating-model.md?raw';
import { extractDiagrams } from './diagrams';

describe('extractDiagrams', () => {
  it('takes only diagrams tagged for the map', () => {
    const md = [
      '# Doc', '<!-- map: Первая -->', '```mermaid', 'flowchart LR', '  A --> B', '```',
      'text', '```mermaid', 'flowchart LR', '  X --> Y', '```',
      '<!-- map: Не диаграмма -->', '```ts', 'const a = 1;', '```',
    ].join('\n');
    expect(extractDiagrams(md)).toEqual([{ title: 'Первая', code: 'flowchart LR\n  A --> B' }]);
  });
  it('handles Windows line endings', () => {
    expect(extractDiagrams('<!-- map: T -->\r\n```mermaid\r\nflowchart LR\r\n```')).toEqual([{ title: 'T', code: 'flowchart LR' }]);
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
});
