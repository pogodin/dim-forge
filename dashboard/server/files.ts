// Serves images stored in the factory repos to the dashboard, so issues show screenshots without a trip to GitHub.
// Only image files, only the configured repos; the GitHub token stays on the server.
import { repos, type Env } from './decisions';

const TYPES: Record<string, string> = { png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg', gif: 'image/gif', webp: 'image/webp' };

/** Turns a GitHub file URL (blob or raw) of a factory repo into {repo, ref, path}; anything else gives null. */
export function parseRepoFileUrl(url: string, allowed: string[]): { repo: string; ref: string; path: string } | null {
  const m = /^https:\/\/(?:github\.com\/([^/]+\/[^/]+)\/(?:blob|raw)\/|raw\.githubusercontent\.com\/([^/]+\/[^/]+)\/)([^/?#]+)\/([^?#]+)/.exec(url);
  if (!m) return null;
  const repo = m[1] ?? m[2];
  if (!allowed.includes(repo)) return null;
  return { repo, ref: decodeURIComponent(m[3]), path: decodeURIComponent(m[4]) };
}

export async function fetchImage(env: Env, q: { repo: string; ref: string; path: string }, f: typeof fetch = fetch): Promise<Response> {
  if (!repos(env).includes(q.repo)) return new Response('unknown repo', { status: 400 });
  const ext = q.path.split('.').pop()?.toLowerCase() ?? '';
  if (!TYPES[ext] || q.path.includes('..')) return new Response('not an image', { status: 400 });
  const res = await f(`https://api.github.com/repos/${q.repo}/contents/${q.path.split('/').map(encodeURIComponent).join('/')}?ref=${encodeURIComponent(q.ref)}`, {
    headers: { Authorization: `Bearer ${env.GITHUB_TOKEN}`, Accept: 'application/vnd.github.raw', 'User-Agent': 'dim-forge-dashboard', 'X-GitHub-Api-Version': '2022-11-28' },
  });
  if (!res.ok) return new Response('not found', { status: res.status === 404 ? 404 : 502 });
  return new Response(res.body, { headers: { 'Content-Type': TYPES[ext], 'Cache-Control': 'private, max-age=3600', 'X-Content-Type-Options': 'nosniff' } });
}
