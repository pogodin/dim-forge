import type { Decision } from '../server/decisions';
import type { ScreenShot } from '../server/shots';

export interface ShotText { title: string; change: string }

/** What the reviewer wrote about this screen; a "-dark" screen shares the text of its light twin. */
export function shotText(d: Decision, s: ScreenShot): ShotText {
  const note = (name: string) => d.ui_changes?.find((c) => c.screen === name);
  const own = note(s.name);
  const twin = s.name.endsWith('-dark') ? note(s.name.slice(0, -5)) : undefined;
  const title = own?.title_ru || (twin?.title_ru ? `${twin.title_ru}, тёмная тема` : s.title);
  const c = own ?? twin;
  const change = (c?.text_ru || c?.text || '').trim();
  if (change) return { title, change };
  if (!s.before) return { title, change: 'Это новый экран.' };
  if (!s.after) return { title, change: 'Этот экран убран.' };
  return { title, change: 'Описания пока нет. То, что отличается, обведено рамкой.' };
}
