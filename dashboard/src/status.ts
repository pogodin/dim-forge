// Shape of factory/status.json and the little logic the status page needs.
export type StageStatus = 'done' | 'active' | 'next' | 'waiting';

export interface Status {
  updated: string;
  title: string;
  goal: string;
  eta: string;
  etaNote?: string;
  needsYou: { when: string; now?: boolean; title: string; detail?: string; time?: string }[];
  plan: { when: string; title: string; detail?: string; who: string; status: StageStatus; doneOn?: string }[];
  inProgress: { title: string; detail?: string; since?: string; idle?: boolean }[];
  done: { date: string; text: string }[];
  decisions: { status: 'accepted' | 'proposed'; title: string; detail?: string; date?: string; link?: string }[];
  techLink?: string;
}

export function progress(plan: Status['plan']): { done: number; total: number; percent: number } {
  const done = plan.filter((s) => s.status === 'done').length;
  const total = plan.length;
  return { done, total, percent: total ? Math.round((done / total) * 100) : 0 };
}

/** Throws with a readable message when status.json is missing a required field. */
export function validate(s: unknown): Status {
  const o = s as Record<string, unknown>;
  for (const k of ['updated', 'title', 'goal', 'eta']) if (typeof o?.[k] !== 'string') throw new Error(`status.json: "${k}" must be text`);
  for (const k of ['needsYou', 'plan', 'inProgress', 'done', 'decisions']) if (!Array.isArray(o[k])) throw new Error(`status.json: "${k}" must be a list`);
  const bad = (o.plan as { status?: string }[]).find((p) => !['done', 'active', 'next', 'waiting'].includes(p.status ?? ''));
  if (bad) throw new Error(`status.json: unknown plan status "${bad.status}"`);
  return o as unknown as Status;
}

/** "20 дек, 09:15" in the viewer's local time. */
export function formatUpdated(iso: string): string {
  const d = new Date(iso);
  if (isNaN(d.getTime())) return iso;
  return d.toLocaleString('ru-RU', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'}).replace('.', '');
}
