import { describe, expect, it } from 'vitest';
import { combineChecks, extractSummary, gateOf, sortInbox, toGateItem, type RawPr } from './gates';

const pr = (over: Partial<RawPr> = {}): RawPr => ({
  repo: 'pogodin/gym-tracker', number: 1, title: 't', body: null, html_url: 'u',
  created_at: '2026-12-20T00:00:00Z', updated_at: '2026-12-20T00:00:00Z', labels: [{ name: 'gate:spec' }], ...over,
});

describe('gateOf', () => {
  it('finds the gate label', () => expect(gateOf([{ name: 'x' }, { name: 'gate:release' }])).toBe('release'));
  it('returns null without one', () => expect(gateOf([{ name: 'kaizen' }])).toBeNull());
});

describe('extractSummary', () => {
  it('uses the Summary section and skips attribution', () => {
    const body = '<!-- a -->\n_Requested by **S**_\n\n## Summary\nSpec v1 for MVP.\n\n## Evidence\nx';
    expect(extractSummary(body)).toBe('Spec v1 for MVP.');
  });
  it('falls back to the first paragraph', () => expect(extractSummary('## Title\n\nFirst para.\n\nSecond.')).toBe('First para.'));
  it('truncates', () => expect(extractSummary('a'.repeat(50), 10)).toHaveLength(10));
});

describe('combineChecks', () => {
  it('none', () => expect(combineChecks([])).toBe('none'));
  it('failure wins', () => expect(combineChecks(['success', 'failure', 'pending'])).toBe('failure'));
  it('pending', () => expect(combineChecks(['success', 'in_progress'])).toBe('pending'));
  it('success', () => expect(combineChecks(['success', 'neutral', 'skipped'])).toBe('success'));
});

describe('toGateItem / sortInbox', () => {
  const now = new Date('2026-12-20T10:00:00Z');
  it('ignores non-gate PRs', () => expect(toGateItem(pr({ labels: [] }), 'none', now)).toBeNull());
  it('computes waiting hours and sent-back', () => {
    const i = toGateItem(pr({ labels: [{ name: 'gate:spec' }, { name: 'status:sent-back' }] }), 'success', now)!;
    expect(i.waitingHours).toBe(10);
    expect(i.sentBack).toBe(true);
  });
  it('orders ready items first, then by pipeline stage', () => {
    const a = toGateItem(pr({ number: 1, labels: [{ name: 'gate:release' }] }), 'success', now)!;
    const b = toGateItem(pr({ number: 2, labels: [{ name: 'gate:spec' }, { name: 'status:sent-back' }] }), 'success', now)!;
    const c = toGateItem(pr({ number: 3, labels: [{ name: 'gate:architecture' }] }), 'success', now)!;
    expect(sortInbox([a, b, c]).map((i) => i.number)).toEqual([3, 1, 2]);
  });
});
