import type { Decision } from '../server/decisions';

export interface CardRow { key: string; label: string; text: string; list?: boolean }

/** Russian text for Sergey, falling back to the English field GitHub shows. */
function ru(d: Decision, k: string): string {
  const r = d as Record<string, string | undefined>;
  return (r[`${k}_ru`] || r[k] || '').trim();
}

/**
 * The rows of a decision card, in reading order: problem first, then the solution, then the details
 * (Sergey, 2026-12-21: problem, solution, benefits, trade-offs, alternatives; "Было / Станет" only as
 * optional context after them, never first).
 * Older cards have no problem/solution; their "why" stands in for the problem.
 */
export function cardRows(d: Decision): CardRow[] {
  const problem = ru(d, 'problem') || ru(d, 'why');
  const before = ru(d, 'before');
  const after = ru(d, 'after');
  const rows: CardRow[] = [
    { key: 'problem', label: 'Проблема', text: problem },
    { key: 'solution', label: 'Решение', text: ru(d, 'solution') },
    { key: 'benefits', label: 'Плюсы', text: ru(d, 'benefits') },
    { key: 'tradeoffs', label: 'Trade-offs: чем жертвуем', text: ru(d, 'tradeoffs') },
    { key: 'alternatives', label: 'Альтернативы', text: ru(d, 'alternatives'), list: true },
    { key: 'before', label: 'Было', text: before },
    { key: 'after', label: 'Станет', text: after },
    { key: 'recommendation', label: 'Совет ревьюера', text: ru(d, 'recommendation') },
  ];
  return rows.filter((r) => r.text);
}
