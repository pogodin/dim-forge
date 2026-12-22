import { describe, expect, it, vi } from 'vitest';
import type { Env } from './decisions';
import { latestDigest } from './digest';
import { actOnNeed, listNeeds } from './needs';
import { NOTES_REPO } from './notes';

const env: Env = { GITHUB_TOKEN: 't', DECISION_SIGNING_KEY: 'k' };
const issue = { number: 1, title: 'Pick', html_url: 'u', body: '- line', created_at: '2026-12-22', labels: [{ name: 'status:needs-sergey' }] };
const only = (repo: string, open = true) => vi.fn(async (url: string) =>
  url.includes(repo) ? (open ? Response.json([issue]) : new Response('no', { status: 404 })) : Response.json([]));

describe('private notes', () => {
  it('shows requests and the weekly review from the notes', async () => {
    const f = only(NOTES_REPO) as unknown as typeof fetch;
    expect((await listNeeds(env, f)).map((n) => n.repo)).toEqual([NOTES_REPO]);
    expect((await latestDigest(env, f, 'weekly'))?.lines).toEqual(['line']);
  });
  it('does not look there for the daily digest', async () => {
    const f = only(NOTES_REPO);
    expect(await latestDigest(env, f as unknown as typeof fetch)).toBeNull();
    expect(f.mock.calls.some(([url]) => url.includes(NOTES_REPO))).toBe(false);
  });
  it('keeps the section when only the notes are not readable, but not when a main repository fails', async () => {
    vi.spyOn(console, 'warn').mockImplementation(() => {});
    expect(await listNeeds(env, only(NOTES_REPO, false) as unknown as typeof fetch)).toEqual([]);
    await expect(listNeeds(env, only('pogodin/gym-tracker', false) as unknown as typeof fetch)).rejects.toThrow('404');
  });
  it('accepts an answer to a request in the notes', async () => {
    const f = vi.fn(async (url: string, init?: RequestInit) => Response.json(init?.method === 'GET' ? { ...issue, state: 'open' } : { url }));
    await actOnNeed(env, { repo: NOTES_REPO, number: 1, action: 'reply', text: 'ok' }, f as unknown as typeof fetch);
    expect(f.mock.calls.filter(([, i]) => i?.method === 'POST')).toHaveLength(2);
  });
});
