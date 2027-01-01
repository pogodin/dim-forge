import { describe, expect, it, vi } from 'vitest';
import type { Env } from './decisions';
import { listWork, russian, stateOf } from './work';

const env: Env = { GITHUB_TOKEN: 't', DECISION_SIGNING_KEY: 'k', REPOS: 'a/x,a/y' };
const pull = (number: number, labels: string[] = [], extra: object = {}) => ({
  number, title: `PR ${number}`, body: null, html_url: `https://github.com/a/x/pull/${number}`, created_at: `2026-12-2${number}T00:00:00Z`,
  user: { login: 'pogodin' }, base: { ref: 'main' }, labels: labels.map((name) => ({ name })), ...extra,
});

describe('stateOf', () => {
  it('reads where a pull request stands from its labels', () => {
    expect(stateOf([])).toBe('review');
    expect(stateOf(['status:changes-requested'])).toBe('fixing');
    expect(stateOf(['needs-decision'])).toBe('decision');
    // Sent back by Sergey wins: the card is no longer waiting for them.
    expect(stateOf(['needs-decision', 'status:sent-back'])).toBe('sent-back');
  });
});

describe('russian', () => {
  it('reads the hidden Russian line of a description and nothing else', () => {
    expect(russian('<!-- x -->\n<!-- ru: Блок «Сейчас делается»\n обновляется сам. -->\n## What')).toBe('Блок «Сейчас делается» обновляется сам.');
    expect(russian('## What this is\nEnglish only')).toBeUndefined();
    expect(russian('<!-- ru:   -->')).toBeUndefined();
    expect(russian(null)).toBeUndefined();
  });
});

describe('listWork', () => {
  it('carries the Russian line and never the English title', async () => {
    const f = vi.fn(async (url: string) => new Response(JSON.stringify(url.includes('a/x')
      ? [pull(3, [], { body: '<!-- ru: Новый экран. -->' }), pull(4)] : []))) as unknown as typeof fetch;
    const got = await listWork(env, f);
    expect(got.map((w) => w.text)).toEqual(['Новый экран.', undefined]);
    expect(JSON.stringify(got)).not.toContain('PR 3');
  });
  it('lists open pull requests into main: what waits for the developer first, dependency updates last, no fire drills', async () => {
    const f = vi.fn(async (url: string) => new Response(JSON.stringify(url.includes('a/x')
      ? [pull(3), pull(1, [], { user: { login: 'dependabot[bot]' } }), pull(4, ['needs-decision']), pull(2, [], { base: { ref: 'integration/20261222-a1b2c3' } })]
      : [pull(5, ['status:changes-requested'])]))) as unknown as typeof fetch;
    const got = await listWork(env, f);
    expect(got.map((w) => [w.repo, w.number, w.state, w.update])).toEqual([
      ['a/x', 4, 'decision', false], ['a/y', 5, 'fixing', false], ['a/x', 3, 'review', false], ['a/x', 1, 'review', true],
    ]);
    expect((f as unknown as { mock: { calls: [string][] } }).mock.calls[0][0]).toContain('repos/a/x/pulls?state=open&base=main');
  });
  it('fails loudly when GitHub refuses, so the page falls back to the written list instead of showing "nothing"', async () => {
    const f = vi.fn(async () => new Response('no', { status: 403 })) as unknown as typeof fetch;
    await expect(listWork(env, f)).rejects.toThrow();
  });
});
