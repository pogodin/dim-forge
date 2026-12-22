import { describe, expect, it } from 'vitest';
import { cardRows } from './cardRows';

describe('cardRows', () => {
  it('puts problem and solution first and skips empty fields', () => {
    const rows = cardRows({ problem_ru: 'П', solution_ru: 'Р', benefits_ru: 'B', tradeoffs_ru: 'T', alternatives_ru: '1. A', before_ru: 'Б', after_ru: 'С', recommendation_ru: 'Одобрить', why_ru: '' });
    expect(rows.map((r) => r.label)).toEqual(['Проблема', 'Решение', 'Плюсы', 'Trade-offs: чем жертвуем', 'Альтернативы', 'Было', 'Станет', 'Совет ревьюера']);
    expect(rows.find((r) => r.key === 'alternatives')?.list).toBe(true);
  });
  it('pictures replace the before/after text', () => {
    expect(cardRows({ problem_ru: 'П', before_ru: 'Б', after_ru: 'С' }, true).map((r) => r.key)).toEqual(['problem']);
  });
  it('old cards: "why" becomes the problem and leads', () => {
    const rows = cardRows({ before_ru: 'Б', after_ru: 'С', why_ru: 'Потому что' });
    expect(rows.map((r) => [r.label, r.text])).toEqual([['Проблема', 'Потому что'], ['Было', 'Б'], ['Станет', 'С']]);
  });
  it('falls back to English when there is no Russian copy', () => {
    expect(cardRows({ problem: 'P' })[0].text).toBe('P');
  });
});
