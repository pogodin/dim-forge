// Minimal GitHub REST client for the Gate Inbox. Runs in the browser with a
// personal access token the user pastes in (kept in localStorage only).
import { combineChecks, GATES, SENT_BACK_LABEL, toGateItem, type CheckState, type GateItem, type RawPr } from './gates';

const API = 'https://api.github.com';

async function gh<T>(token: string, path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(`${API}${path}`, {
    ...init,
    headers: {
      Accept: 'application/vnd.github+json',
      Authorization: `Bearer ${token}`,
      'X-GitHub-Api-Version': '2022-11-28',
      ...(init.body ? { 'Content-Type': 'application/json' } : {}),
    },
  });
  if (!res.ok) throw new Error(`GitHub ${res.status}: ${(await res.text()).slice(0, 200)}`);
  return (res.status === 204 ? undefined : await res.json()) as T;
}

async function checksFor(token: string, repo: string, number: number): Promise<CheckState> {
  const pull = await gh<{ head: { sha: string } }>(token, `/repos/${repo}/pulls/${number}`);
  const sha = pull.head.sha;
  const [runs, status] = await Promise.all([
    gh<{ check_runs: { status: string; conclusion: string | null }[] }>(token, `/repos/${repo}/commits/${sha}/check-runs?per_page=100`),
    gh<{ statuses: { state: string }[] }>(token, `/repos/${repo}/commits/${sha}/status`),
  ]);
  return combineChecks([
    ...runs.check_runs.map((r) => (r.status === 'completed' ? (r.conclusion ?? 'neutral') : r.status)),
    ...status.statuses.map((s) => s.state),
  ]);
}

export async function loadInbox(token: string, repos: string[]): Promise<GateItem[]> {
  const labels = GATES.map((g) => `"gate:${g}"`).join(',');
  const q = `is:pr is:open label:${labels} ${repos.map((r) => `repo:${r}`).join(' ')}`;
  const search = await gh<{ items: (Omit<RawPr, 'repo'> & { repository_url: string; draft?: boolean })[] }>(
    token,
    `/search/issues?per_page=100&q=${encodeURIComponent(q)}`,
  );
  const items = await Promise.all(
    search.items.map(async (it) => {
      const repo = it.repository_url.split('/repos/')[1];
      const checks = await checksFor(token, repo, it.number).catch((): CheckState => 'none');
      return toGateItem({ ...it, repo }, checks);
    }),
  );
  return items.filter((i): i is GateItem => i !== null);
}

/** Approve = merge. Agents open PRs under Sergey's account, so GitHub's own "Approve" is not available to him. */
export async function approve(token: string, item: GateItem): Promise<void> {
  await gh(token, `/repos/${item.repo}/pulls/${item.number}/merge`, {
    method: 'PUT',
    body: JSON.stringify({ merge_method: 'squash' }),
  });
}

/** Send back = comment with the reason + status:sent-back label. The agent revises and removes the label. */
export async function sendBack(token: string, item: GateItem, reason: string): Promise<void> {
  await gh(token, `/repos/${item.repo}/issues/${item.number}/comments`, {
    method: 'POST',
    body: JSON.stringify({ body: `**Sent back at gate:${item.gate}**\n\n${reason}` }),
  });
  await gh(token, `/repos/${item.repo}/issues/${item.number}/labels`, {
    method: 'POST',
    body: JSON.stringify({ labels: [SENT_BACK_LABEL] }),
  });
}
