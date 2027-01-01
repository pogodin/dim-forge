import { describe, expect, it, vi } from 'vitest';

vi.mock('../../factory/decision/people.json', () => ({ default: {
  factory: 'f/factory', owner: 'ann', products: { 'f/app': 'bob', 'f/other': 'ann' }, people: { ann: { name: 'Ann' }, bob: { name: 'Bob' } },
} }));
const { decide, repos } = await import('./decisions');
const { nameOf, ownerOf } = await import('./people');
const env = { GITHUB_TOKEN: 't', DECISION_SIGNING_KEY: 'k' };

describe('who decides', () => {
  it('the owner of the product, otherwise the owner of the factory', () => {
    expect(['f/app', 'f/other', 'f/factory', 'x/y'].map(ownerOf)).toEqual(['bob', 'ann', 'ann', 'ann']);
    expect([nameOf('bob'), nameOf('nobody')]).toEqual(['Bob', 'nobody']);
    expect(repos(env)).toEqual(['f/factory', 'f/app', 'f/other']);
  });
  it('nobody approves or sends back in the product of somebody else', async () => {
    const f = vi.fn();
    for (const action of ['approve', 'send-back'] as const) {
      await expect(decide(env, { repo: 'f/app', pr: 1, sha: 's', action, reason: 'r' }, f)).rejects.toThrow('Bob decides about f/app');
    }
    expect(f).not.toHaveBeenCalled();
  });
});
