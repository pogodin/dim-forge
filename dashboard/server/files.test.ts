import { describe, expect, it, vi } from 'vitest';
import type { Env } from './decisions';
import { fetchImage, parseRepoFileUrl } from './files';

const allowed = ['pogodin/dim-forge', 'pogodin/gym-tracker'];
const env: Env = { GITHUB_TOKEN: 't', DECISION_SIGNING_KEY: 'k' };

describe('parseRepoFileUrl', () => {
  it('reads blob, raw and raw.githubusercontent URLs of factory repos', () => {
    expect(parseRepoFileUrl('https://github.com/pogodin/dim-forge/blob/main/review/a%20b.png?raw=true', allowed)).toEqual({ repo: 'pogodin/dim-forge', ref: 'main', path: 'review/a b.png' });
    expect(parseRepoFileUrl('https://raw.githubusercontent.com/pogodin/gym-tracker/abc123/docs/x.jpg', allowed)).toEqual({ repo: 'pogodin/gym-tracker', ref: 'abc123', path: 'docs/x.jpg' });
  });
  it('ignores other repos and other sites', () => {
    expect(parseRepoFileUrl('https://github.com/evil/repo/blob/main/a.png', allowed)).toBeNull();
    expect(parseRepoFileUrl('https://example.com/a.png', allowed)).toBeNull();
  });
});

describe('fetchImage', () => {
  it('serves images only, with the right type, through the contents API', async () => {
    const f = vi.fn(async () => new Response('PNG', { status: 200 }));
    const r = await fetchImage(env, { repo: 'pogodin/dim-forge', ref: 'main', path: 'review/a b.png' }, f as unknown as typeof fetch);
    expect(r.headers.get('Content-Type')).toBe('image/png');
    expect((f.mock.calls[0] as unknown as [string])[0]).toBe('https://api.github.com/repos/pogodin/dim-forge/contents/review/a%20b.png?ref=main');
    expect((await fetchImage(env, { repo: 'pogodin/dim-forge', ref: 'main', path: '.github/x.yml' }, f as unknown as typeof fetch)).status).toBe(400);
    expect((await fetchImage(env, { repo: 'evil/x', ref: 'main', path: 'a.png' }, f as unknown as typeof fetch)).status).toBe(400);
  });
});
