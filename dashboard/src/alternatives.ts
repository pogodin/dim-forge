/**
 * Alternatives on a decision card are always a numbered list, one item per alternative, even when
 * there is only one (the developer, 2026-12-21). The reviewer is asked to write them that way; this also
 * fixes older cards and anything that slips through:
 *   - already a numbered list: kept as is;
 *   - several lines (bullets or plain): each line becomes an item;
 *   - one paragraph (older cards wrote one alternative per sentence): each sentence becomes an item.
 */
export function asNumberedList(text: string): string {
  const t = text.trim();
  if (!t) return '';
  if (/^\s*1[.)]\s/m.test(t)) return t;
  let items = t.split(/\n+/).map((l) => l.replace(/^\s*[-*•]\s+/, '').trim()).filter(Boolean);
  if (items.length === 1) items = items[0].split(/(?<=[.!?])\s+(?=[A-ZА-ЯЁ])/);
  return items.map((it, i) => `${i + 1}. ${it}`).join('\n');
}
