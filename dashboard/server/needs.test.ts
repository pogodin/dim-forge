import { describe, expect, it, vi } from 'vitest';
import type { Env } from './decisions';
import { closeNeed, listNeeds, parseBody } from './needs';

const env: Env = { GITHUB_TOKEN: 't', DECISION_SIGNING_KEY: 'k', REPOS: 'a/x,a/y' };
const json = (v: unknown) => new Response(JSON.stringify(v), { status: 200 });

describe('parseBody', () => {
  it('reads When/Time/Now and the first plain line', () => {
    expect(parseBody('When: 22 дек\nTime: 10 мин\n\n## Нужно разрешить actions\nдальше')).toEqual({ now: false, when: '22 дек', time: '10 мин', detail: 'Нужно разрешить actions' });
  });
  it('Now: yes defaults When to "Сейчас"', () => expect(parseBody('Now: да')).toEqual({ now: true, when: 'Сейчас' }));
  it('handles an empty body', () => expect(parseBody(null)).toEqual({ now: false }));
});

describe('listNeeds', () => {
  it('merges repos, skips PRs already in decisions, puts "now" first then oldest', async () => {
    const f = vi.fn(async (url: string) => url.includes('a/x')
      ? json([{ number: 1, title: 'old', html_url: 'u1', body: '', created_at: '2026-01-01', labels: [] }, { number: 2, title: 'dup', html_url: 'u2', body: '', created_at: '2026-01-01', pull_request: {}, labels: [{ name: 'needs-decision' }] }, { number: 3, title: 'pr', html_url: 'u3', body: 'Now: yes', created_at: '2026-01-02', pull_request: {}, labels: [] }])
      : json([{ number: 5, title: 'urgent', html_url: 'u5', body: 'Now: yes', created_at: '2026-02-01', labels: [] }]));
    const r = await listNeeds(env, f as unknown as typeof fetch);
    expect(r.map((n) => n.title)).toEqual(['urgent', 'old', 'pr']);
    expect(r.find((n) => n.title === 'pr')?.isPr).toBe(true);
    expect(f.mock.calls[0][0]).toContain('labels=status%3Aneeds-sergey&state=open');
  });
});

describe('closeNeed', () => {
  it('refuses unknown repos and issues without the label', async () => {
    await expect(closeNeed(env, { repo: 'evil/z', number: 1 })).rejects.toThrow('unknown repo');
    const f = vi.fn(async () => json({ labels: [{ name: 'bug' }] }));
    await expect(closeNeed(env, { repo: 'a/x', number: 1 }, f as unknown as typeof fetch)).rejects.toThrow('not a needs-sergey');
    const pr = vi.fn(async () => json({ pull_request: {}, labels: [{ name: 'status:needs-sergey' }] }));
    await expect(closeNeed(env, { repo: 'a/x', number: 1 }, pr as unknown as typeof fetch)).rejects.toThrow('PRs are not');
  });
  it('comments, then closes', async () => {
    const f = vi.fn(async () => json({ labels: [{ name: 'status:needs-sergey' }] }));
    await closeNeed(env, { repo: 'a/x', number: 3 }, f as unknown as typeof fetch);
    const calls = f.mock.calls as unknown as [string, RequestInit][];
    expect(calls.map(([u, i]) => `${i.method} ${u.replace('https://api.github.com/', '')}`)).toEqual([
      'GET repos/a/x/issues/3', 'POST repos/a/x/issues/3/comments', 'PATCH repos/a/x/issues/3',
    ]);
  });
});
