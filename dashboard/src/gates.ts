// Pure logic for the Gate Inbox: turns GitHub PR data into inbox items.
export const GATES = ['spec', 'architecture', 'acceptance', 'release'] as const;
export type Gate = (typeof GATES)[number];
export type CheckState = 'success' | 'failure' | 'pending' | 'none';

export interface RawPr {
  repo: string; // owner/name
  number: number;
  title: string;
  body: string | null;
  html_url: string;
  created_at: string;
  updated_at: string;
  draft?: boolean;
  labels: { name: string }[];
}

export interface GateItem {
  repo: string;
  number: number;
  title: string;
  gate: Gate;
  url: string;
  summary: string;
  waitingHours: number;
  checks: CheckState;
  sentBack: boolean;
  draft: boolean;
}

export const SENT_BACK_LABEL = 'status:sent-back';

export function gateOf(labels: { name: string }[]): Gate | null {
  for (const g of GATES) if (labels.some((l) => l.name === `gate:${g}`)) return g;
  return null;
}

/** Text under a "Summary" heading, else the first real paragraph. Attribution lines are skipped. */
export function extractSummary(body: string | null, maxLen = 400): string {
  if (!body) return '';
  const lines = body
    .split(/\r?\n/)
    .filter((l) => !l.startsWith('<!--') && !/^_Requested by/.test(l));
  const text = lines.join('\n');
  const m = text.match(/^#{1,6}\s*Summary\s*\n([\s\S]*?)(?=\n#{1,6}\s|$)/im);
  const raw = (m ? m[1] : text.split(/\n\s*\n/).find((p) => p.trim() && !/^#/.test(p.trim())) ?? '').trim();
  return raw.length > maxLen ? raw.slice(0, maxLen - 1).trimEnd() + '…' : raw;
}

/** Collapse GitHub check runs and commit statuses into one state. */
export function combineChecks(states: string[]): CheckState {
  if (states.length === 0) return 'none';
  if (states.some((s) => ['failure', 'error', 'cancelled', 'timed_out', 'action_required'].includes(s))) return 'failure';
  if (states.some((s) => ['pending', 'queued', 'in_progress', 'waiting', 'requested'].includes(s))) return 'pending';
  return 'success';
}

export function toGateItem(pr: RawPr, checks: CheckState, now: Date = new Date()): GateItem | null {
  const gate = gateOf(pr.labels);
  if (!gate) return null;
  return {
    repo: pr.repo,
    number: pr.number,
    title: pr.title,
    gate,
    url: pr.html_url,
    summary: extractSummary(pr.body),
    waitingHours: Math.max(0, (now.getTime() - new Date(pr.updated_at).getTime()) / 36e5),
    checks,
    sentBack: pr.labels.some((l) => l.name === SENT_BACK_LABEL),
    draft: !!pr.draft,
  };
}

/** What needs Sergey first: ready (not sent back, not draft), then by pipeline order, then longest waiting. */
export function sortInbox(items: GateItem[]): GateItem[] {
  const rank = (i: GateItem) => (i.sentBack || i.draft ? 1 : 0);
  return [...items].sort(
    (a, b) => rank(a) - rank(b) || GATES.indexOf(a.gate) - GATES.indexOf(b.gate) || b.waitingHours - a.waitingHours,
  );
}
