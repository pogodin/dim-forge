import { describe, expect, it } from 'vitest';
import type { ScreenShot } from '../server/shots';
import { shotText } from './shotText';

const pic = { file: 'a.png', width: 390, height: 844 };
const shot = (name: string, o: Partial<ScreenShot> = {}): ScreenShot => ({ name, title: 'Workout', before: pic, after: pic, regions: [], ...o });
const d = { ui_changes: [{ screen: 'workout', title_ru: 'Тренировка', text: 'Bigger button', text_ru: 'Кнопка больше' }] };

describe('shotText', () => {
  it('uses the reviewer words for the screen, also for its dark twin', () => {
    expect(shotText(d, shot('workout'))).toEqual({ title: 'Тренировка', change: 'Кнопка больше' });
    expect(shotText(d, shot('workout-dark'))).toEqual({ title: 'Тренировка, тёмная тема', change: 'Кнопка больше' });
  });
  it('always says something, even without a description', () => {
    expect(shotText({}, shot('x')).change).toMatch(/рамкой/);
    expect(shotText({}, shot('x', { before: null })).change).toMatch(/новый экран/);
    expect(shotText({}, shot('x', { after: null })).change).toMatch(/убран/);
  });
});
