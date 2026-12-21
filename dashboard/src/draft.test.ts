import { beforeEach, describe, expect, it } from 'vitest';
import { readDraft, writeDraft } from './draft';

const store = new Map<string, string>();
beforeEach(() => {
  store.clear();
  (globalThis as { localStorage?: unknown }).localStorage = {
    getItem: (k: string) => store.get(k) ?? null,
    setItem: (k: string, v: string) => void store.set(k, v),
    removeItem: (k: string) => void store.delete(k),
  };
});

describe('drafts', () => {
  it('survive a remount and are removed when cleared', () => {
    writeDraft('decision:pogodin/dim-forge#26', 'long comment');
    expect(readDraft('decision:pogodin/dim-forge#26')).toBe('long comment');
    writeDraft('decision:pogodin/dim-forge#26', '');
    expect(store.size).toBe(0);
  });
  it('without storage just returns empty', () => {
    (globalThis as { localStorage?: unknown }).localStorage = undefined;
    expect(readDraft('x')).toBe('');
    expect(() => writeDraft('x', 'y')).not.toThrow();
  });
});
