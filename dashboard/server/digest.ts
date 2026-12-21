// Live data for "Что изменилось": the newest issue labelled `digest` in the factory repos.
// The digest workflow (.github/workflows/digest.yml) writes one such issue a day. See factory/digest.md.
import { github, repos, type Env } from './decisions';

export const DIGEST_LABEL = 'digest';

export interface Digest {
  title: string;
  url: string;
  date: string;
  lines: string[];
}

interface Issue { title: string; html_url: string; body: string | null; created_at: string; pull_request?: unknown }

/** The digest is the bullet list at the top of the issue body; everything from the first `---` on is footer. */
export function parseDigest(body: string | null): string[] {
  const main = (body ?? '').split(/^---\s*$/m)[0];
  return main.split(/\r?\n/).map((l) => /^\s*[-*]\s+(.+?)\s*$/.exec(l)?.[1]).filter((l): l is string => !!l);
}

export async function latestDigest(env: Env, f: typeof fetch = fetch): Promise<Digest | null> {
  const gh = github(env, f);
  const newest = (await Promise.all(repos(env).map((repo) =>
    gh<Issue[]>(`repos/${repo}/issues?labels=${DIGEST_LABEL}&state=all&sort=created&direction=desc&per_page=5`),
  ))).flat().filter((i) => !i.pull_request).sort((a, b) => b.created_at.localeCompare(a.created_at))[0];
  if (!newest) return null;
  const lines = parseDigest(newest.body);
  return lines.length ? { title: newest.title, url: newest.html_url, date: newest.created_at, lines } : null;
}
