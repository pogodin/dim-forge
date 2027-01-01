// Live data for "Сейчас делается": the open pull requests of the factory repos, read at request time.
// Nothing English is shown: each line is the Russian sentence its author hid in the description (CLAUDE.md, "Merging").
// Before this the list was written by hand in factory/status.json and went stale within two days (24 December 2026).
import { DEFAULT_REPOS, github, type Env } from './decisions';

/** Where an open pull request stands, in the order the developer cares about. */
export type WorkState = 'decision' | 'sent-back' | 'fixing' | 'review';

export interface Work {
  repo: string;
  number: number;
  url: string;
  /** One plain Russian sentence saying what the change gives, from the hidden `<!-- ru: ... -->` line of the
   *  pull request's description. Absent when the author wrote none: the page then says so instead of showing English. */
  text?: string;
  state: WorkState;
  since: string;
  /** A dependency update opened by Dependabot, not an agent's work. */
  update: boolean;
}

interface Pull {
  number: number; title: string; body: string | null; html_url: string; created_at: string; draft?: boolean;
  user?: { login: string }; base: { ref: string }; labels: { name: string }[];
}

const repos = (env: Env) => (env.REPOS ? env.REPOS.split(',').map((r) => r.trim()).filter(Boolean) : DEFAULT_REPOS);
const ORDER: WorkState[] = ['decision', 'sent-back', 'fixing', 'review'];

/** The Russian line of a pull request description: `<!-- ru: Одно предложение. -->`. GitHub hides it; the dashboard shows it. */
export function russian(body: string | null): string | undefined {
  const m = /<!--\s*ru:\s*([\s\S]*?)\s*-->/i.exec(body ?? '');
  const text = m?.[1].replace(/\s+/g, ' ').trim();
  return text ? text.slice(0, 300) : undefined;
}

export function stateOf(labels: string[]): WorkState {
  if (labels.includes('status:sent-back')) return 'sent-back';
  if (labels.includes('needs-decision')) return 'decision';
  if (labels.includes('status:changes-requested')) return 'fixing';
  return 'review';
}

/** Open pull requests into `main`. Fire-drill pull requests go into a throwaway branch and are never listed. */
export async function listWork(env: Env, f: typeof fetch = fetch): Promise<Work[]> {
  const gh = github(env, f);
  const all = await Promise.all(repos(env).map(async (repo) => {
    const pulls = await gh<Pull[]>(`repos/${repo}/pulls?state=open&base=main&per_page=100`);
    return pulls.filter((p) => p.base.ref === 'main').map((p): Work => ({
      repo, number: p.number, url: p.html_url, since: p.created_at, ...(russian(p.body) ? { text: russian(p.body) } : {}),
      state: stateOf(p.labels.map((l) => l.name)), update: p.user?.login === 'dependabot[bot]',
    }));
  }));
  // Agents' work before dependency updates; inside each, what waits for the developer first, then oldest first.
  return all.flat().sort((a, b) => Number(a.update) - Number(b.update)
    || ORDER.indexOf(a.state) - ORDER.indexOf(b.state) || a.since.localeCompare(b.since));
}
