import { toGateItem, type GateItem } from './gates';

// Sample data shown when no token is set, so the dashboard can be tried offline.
const now = new Date();
const hoursAgo = (h: number) => new Date(now.getTime() - h * 36e5).toISOString();

export const demoItems: GateItem[] = [
  toGateItem({ repo: 'pogodin/gym-tracker', number: 12, title: 'Spec v1: MVP features and acceptance scenarios', html_url: 'https://github.com/pogodin/gym-tracker', created_at: hoursAgo(5), updated_at: hoursAgo(3), labels: [{ name: 'gate:spec' }], body: '## Summary\n14 features, 31 business rules, 9 end-to-end scenarios. Out of scope for v1: social sharing, cloud sync.' }, 'success', now)!,
  toGateItem({ repo: 'pogodin/gym-tracker', number: 13, title: 'Architecture: storage, AI-adaptable UI, data safety', html_url: 'https://github.com/pogodin/gym-tracker', created_at: hoursAgo(2), updated_at: hoursAgo(1), labels: [{ name: 'gate:architecture' }], body: '## Summary\nKeep React + Capacitor + SQLite. Add a migration layer and daily local backup. UI driven by a screen schema the AI can edit.' }, 'pending', now)!,
  toGateItem({ repo: 'pogodin/gym-tracker', number: 9, title: 'Test build 0.1.0 for Android and iPhone', html_url: 'https://github.com/pogodin/gym-tracker', created_at: hoursAgo(30), updated_at: hoursAgo(26), labels: [{ name: 'gate:acceptance' }, { name: 'status:sent-back' }], body: '## Summary\nBuild links inside. Regression drill passed.' }, 'failure', now)!,
];
