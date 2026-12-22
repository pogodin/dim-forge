import { describe, expect, it } from 'vitest';
import { loadShots } from './shots';

const screen = { name: 'workout', title: 'Workout', before: null, after: { file: 'workout-after.png', width: 390, height: 844 }, regions: [] };
const gh = (routes: Record<string, unknown>) => async <T,>(path: string): Promise<T> => {
  if (!(path in routes)) throw new Error('404');
  return routes[path] as T;
};
const manifest = 'repos/pogodin/gym-tracker/contents/pr-5/s1/manifest.json?ref=ui-shots';
const files = 'repos/pogodin/gym-tracker/pulls/5/files?per_page=100';
const content = (o: object) => ({ content: btoa(JSON.stringify(o)).replace(/(.{20})/g, '$1\n') });

describe('loadShots', () => {
  it('reads the manifest of this exact commit', async () => {
    expect(await loadShots(gh({ [manifest]: content({ screens: [screen] }) }), 'pogodin/gym-tracker', 5, 's1'))
      .toEqual({ state: 'ready', dir: 'pr-5/s1', screens: [screen] });
  });
  it('says pictures are missing when interface files changed and none were taken for this commit', async () => {
    const f = { [files]: [{ filename: 'src/ui/screens/Workout.tsx' }] };
    expect(await loadShots(gh(f), 'pogodin/gym-tracker', 5, 's1')).toEqual({ state: 'missing' });
  });
  it('stays silent when nothing on screen changed', async () => {
    expect(await loadShots(gh({ [manifest]: content({ screens: [] }) }), 'pogodin/gym-tracker', 5, 's1')).toBeUndefined();
    expect(await loadShots(gh({ [files]: [{ filename: 'worker/src/ai.ts' }, { filename: 'src/ui/layout/adaptive.test.tsx' }] }), 'pogodin/gym-tracker', 5, 's1')).toBeUndefined();
    expect(await loadShots(gh({}), 'pogodin/gym-tracker', 5, 's1')).toBeUndefined();
  });
});
