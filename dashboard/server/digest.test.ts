import { describe, expect, it, vi } from 'vitest';
import type { Env } from './decisions';
import { latestDigest, parseDigest } from './digest';

const env: Env = { GITHUB_TOKEN: 't', DECISION_SIGNING_KEY: 'k', REPOS: 'a/x,a/y' };
const json = (v: unknown) => new Response(JSON.stringify(v), { status: 200 });

describe('parseDigest', () => {
  it('prefers the Russian dashboard block', () => {
    const body = '- English one\n- English two\n\n<details><summary>Dashboard text (ru)</summary>\n\n- Первое\n- Второе\n</details>\n\n<details><summary>Facts</summary>\n\n- not a line\n</details>\n\n---\n_footer_';
    expect(parseDigest(body)).toEqual(['Первое', 'Второе']);
  });
  it('without that block takes the top bullets only', () => {
    expect(parseDigest('- One\n\n<details><summary>Facts</summary>\n\n- not a line\n</details>')).toEqual(['One']);
  });
  it('takes the bullets and ignores the footer', () => {
    expect(parseDigest('- Первое\n* Второе \n\nтекст\n\n---\n- не строка дайджеста')).toEqual(['Первое', 'Второе']);
  });
  it('handles an empty body', () => expect(parseDigest(null)).toEqual([]));
});

describe('latestDigest', () => {
  it('picks the newest digest issue across repos and skips PRs', async () => {
    const f = vi.fn(async (url: string) => url.includes('a/x')
      ? json([{ title: 'old', html_url: 'u1', body: '- a', created_at: '2026-12-20T15:00:00Z' }])
      : json([{ title: 'pr', html_url: 'u3', body: '- p', created_at: '2026-12-22T15:00:00Z', pull_request: {} }, { title: 'new', html_url: 'u2', body: '- b\n- c', created_at: '2026-12-21T15:00:00Z' }]));
    const d = await latestDigest(env, f as unknown as typeof fetch);
    expect(d).toEqual({ title: 'new', url: 'u2', date: '2026-12-21T15:00:00Z', lines: ['b', 'c'] });
    expect(f.mock.calls[0][0]).toContain('labels=digest&state=all');
  });
  it('asks for the drill label when told to', async () => {
    const f = vi.fn(async () => json([]));
    await latestDigest(env, f as unknown as typeof fetch, 'drill');
    expect((f.mock.calls as unknown as [string][])[0][0]).toContain('labels=drill&state=all');
  });
  it('asks for the weekly label when told to', async () => {
    const f = vi.fn(async () => json([]));
    await latestDigest(env, f as unknown as typeof fetch, 'weekly');
    expect((f.mock.calls as unknown as [string][])[0][0]).toContain('labels=weekly&state=all');
  });
  it('returns null when there is no digest or it has no lines', async () => {
    expect(await latestDigest(env, (async () => json([])) as unknown as typeof fetch)).toBeNull();
    expect(await latestDigest(env, (async () => json([{ title: 't', html_url: 'u', body: 'пусто', created_at: '2026-12-21' }])) as unknown as typeof fetch)).toBeNull();
  });
});
