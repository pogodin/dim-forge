import { describe, expect, it } from 'vitest';
import { asNumberedList } from './alternatives';

describe('asNumberedList', () => {
  it('keeps a numbered list with sub-bullets as is', () => {
    const t = '1. Keep two buttons\n   - show the box only for Send back\n2. Do nothing';
    expect(asNumberedList(t)).toBe(t);
  });
  it('numbers a single alternative too', () => expect(asNumberedList('Keep it as it is.')).toBe('1. Keep it as it is.'));
  it('splits an old one-paragraph card into one item per sentence', () => {
    const t = 'Свой домен вместо workers.dev (нужен домен в Cloudflare). Собирать запросы ai-request вручную без цикла. Сейчас выпустить деплой Worker, публикацию APK и e2e, а AI-цикл отдельным PR.';
    expect(asNumberedList(t)).toBe('1. Свой домен вместо workers.dev (нужен домен в Cloudflare).\n2. Собирать запросы ai-request вручную без цикла.\n3. Сейчас выпустить деплой Worker, публикацию APK и e2e, а AI-цикл отдельным PR.');
  });
  it('turns bullets or lines into numbered items', () => expect(asNumberedList('- A\n- B')).toBe('1. A\n2. B'));
  it('empty stays empty', () => expect(asNumberedList('  ')).toBe(''));
});
