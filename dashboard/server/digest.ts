// Live data for "Что изменилось": the newest issue labelled `digest` in the factory repos.
// The digest workflow (.github/workflows/digest.yml) writes one such issue a day. See factory/digest.md.
import { github, repos, type Env } from './decisions';
import { unlessClosed, withNotes } from './notes';

/** `digest` is the daily one, `weekly` the weekly review, `drill` the fire-drill report; all use the same issue layout. */
export const DIGEST_LABELS = ['digest', 'weekly', 'drill'] as const;
export type DigestKind = (typeof DIGEST_LABELS)[number];

export interface Digest {
  title: string;
  url: string;
  date: string;
  lines: string[];
}

interface Issue { title: string; html_url: string; body: string | null; created_at: string; pull_request?: unknown }

const bullets = (text: string) =>
  text.split(/\r?\n/).map((l) => /^\s*[-*]\s+(.+?)\s*$/.exec(l)?.[1]).filter((l): l is string => !!l);

/**
 * The issue is written in English (GitHub text is English); the lines for the dashboard are the
 * bullets inside the folded "Dashboard text (ru)" block. Without that block, the top bullets are used.
 */
export function parseDigest(body: string | null): string[] {
  const text = body ?? '';
  const ru = /<details><summary>Dashboard text \(ru\)<\/summary>([\s\S]*?)<\/details>/.exec(text);
  return bullets(ru ? ru[1] : text.split(/^(?:---\s*|<details>.*)$/m)[0]);
}

export async function latestDigest(env: Env, f: typeof fetch = fetch, kind: DigestKind = 'digest'): Promise<Digest | null> {
  const gh = github(env, f);
  const newest = (await Promise.all((kind === 'weekly' ? withNotes(env) : repos(env)).map((repo) =>
    unlessClosed(env, repo, gh<Issue[]>(`repos/${repo}/issues?labels=${kind}&state=all&sort=created&direction=desc&per_page=5`), []),
  ))).flat().filter((i) => !i.pull_request).sort((a, b) => b.created_at.localeCompare(a.created_at))[0];
  if (!newest) return null;
  const lines = parseDigest(newest.body);
  return lines.length ? { title: newest.title, url: newest.html_url, date: newest.created_at, lines } : null;
}
