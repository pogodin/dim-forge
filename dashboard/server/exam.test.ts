import { describe, expect, it, vi } from 'vitest';
import type { Env } from './decisions';
import { collectFacts, drillSummary, examRows, scheduledStreak, unattendedStreak, type Facts, type Pull } from './exam';

const env: Env = { GITHUB_TOKEN: 't', DECISION_SIGNING_KEY: 'k', REPOS: 'a/factory,a/app' };
const json = (v: unknown) => new Response(JSON.stringify(v), { status: 200 });
const pr = (n: number, head: string, created: string, merged: string | null): Pull =>
  ({ number: n, head: { ref: head }, base: { ref: 'main' }, created_at: created, merged_at: merged });

const facts: Facts = {
  merged: [
    pr(1, 'claude/a', '2026-12-20T10:00:00Z', '2026-12-20T11:00:00Z'),
    pr(2, 'ai-build/7', '2026-12-21T10:00:00Z', '2026-12-21T13:00:00Z'),
    pr(3, 'ai-build/8', '2026-12-22T10:00:00Z', '2026-12-22T12:00:00Z'),
    pr(4, 'claude/b', '2026-12-21T00:00:00Z', '2026-12-21T04:00:00Z'),
  ],
  approvals: 3, sentBack: 1, asks: 2, problems: 5, problemsOpen: 2,
  drillTitle: 'Fire drill 2026-12-22: 5 of 5 planted defects caught, 0 missed; in batches 5 of 5 named, 0 missed; real PRs 3 of 3 stopped, 0 merged',
  scheduled: [{ conclusion: 'success', created_at: 'c' }, { conclusion: 'success', created_at: 'b' }, { conclusion: 'failure', created_at: 'a' }],
  reviewerRuns: 10,
};

describe('exam numbers', () => {
  it('counts unattended merges in a row from the newest', () => {
    expect(unattendedStreak(facts.merged)).toBe(2);
    expect(unattendedStreak([...facts.merged, pr(5, 'claude/c', 'x', '2026-12-23T00:00:00Z')])).toBe(0);
  });
  it('counts scheduled successes in a row from the newest', () => {
    expect(scheduledStreak(facts.scheduled)).toBe(2);
    expect(scheduledStreak([])).toBe(0);
  });
  it('reads the counts out of a drill report title', () => {
    expect(drillSummary(facts.drillTitle)).toBe('по одному 5 из 5, пачками 5 из 5, настоящими PR 3 из 3');
    expect(drillSummary('Fire drill 2026-12-21: 4 of 5 planted defects caught, 1 missed')).toBe('по одному 4 из 5');
    expect(drillSummary('something else')).toBeNull();
    expect(drillSummary(null)).toBeNull();
  });
  it('builds the six rows from the facts', () => {
    const rows = examRows(facts);
    expect(rows.map((r) => r.n)).toEqual([1, 2, 3, 4, 5, 6]);
    expect(rows[0].state).toBe('none');
    expect(rows[1].value).toBe('2 из 4 влитых; подряд сейчас: 2');
    expect(rows[2].value).toContain('15 обращения к вам на 10 изменений (одобрений 3, возвратов 1, просьб 2)');
    expect(rows[3].value).toContain('Записано проблем: 5, открыто: 2');
    expect(rows[4].value).toContain('настоящими PR 3 из 3');
    expect(rows[4].value).toContain('2 успешных запусков подряд');
    expect(rows[5].value).toContain('2,5 запуска ревьюера на изменение, 2,5 ч от открытия до слияния (медиана)');
  });
  it('says so when there is nothing to count yet', () => {
    const rows = examRows({ ...facts, merged: [], drillTitle: null, scheduled: [] });
    expect(rows[2].value).toBe('Влитых изменений пока нет');
    expect(rows[4].value).toContain('Тревог ещё не было');
    expect(rows[4].state).toBe('partial');
  });
});

describe('collectFacts', () => {
  it('counts only pull requests merged into main since the start, across repos', async () => {
    const f = vi.fn(async (url: string) => {
      if (url.includes('/pulls?')) {
        return json(url.includes('a/factory')
          ? [pr(1, 'claude/a', '2026-12-20T10:00:00Z', '2026-12-20T11:00:00Z'), pr(2, 'claude/old', '2026-12-01T00:00:00Z', '2026-12-02T00:00:00Z'), pr(3, 'claude/closed', '2026-12-21T00:00:00Z', null)]
          : [pr(9, 'ai-build/1', '2026-12-21T10:00:00Z', '2026-12-21T11:00:00Z')]);
      }
      if (url.includes('search/issues')) return json({ total_count: decodeURIComponent(url).includes('Approved by Sergey') ? 2 : 1 });
      if (url.includes('labels=drill')) return json([{ title: 'Fire drill: 5 of 5 planted defects caught', created_at: 'x' }]);
      if (url.includes('digest.yml/runs')) return json({ workflow_runs: [{ conclusion: 'success', created_at: 'x' }] });
      if (url.includes('ai-review.yml/runs')) return json({ total_count: 7 });
      return json([]);
    });
    const got = await collectFacts(env, f as unknown as typeof fetch);
    expect(got.merged.map((p) => p.number)).toEqual([1, 9]);
    expect(got.approvals).toBe(4);      // 2 in each of the two repositories
    expect(got.asks).toBe(2);
    expect(got.reviewerRuns).toBe(14);
    expect(got.drillTitle).toContain('5 of 5');
    const urls = (f.mock.calls as unknown as [string][]).map((c) => c[0]);
    expect(urls.filter((u) => u.includes('/pulls?')).every((u) => u.includes('base=main'))).toBe(true);
    expect(urls.some((u) => u.includes('a/factory/actions/workflows/digest.yml/runs?event=schedule'))).toBe(true);
  });
});
