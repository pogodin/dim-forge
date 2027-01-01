import { describe, expect, it, vi } from 'vitest';
import type { Env } from './decisions';
import { WATCHED, collectFacts, drillSummary, examRows, ideaCounts, lateSchedules, scheduledStreak, scheduleLine, type Facts, type Pull } from './exam';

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
  ideas: [
    { body: 'What: x\nWhy: users ask\nSource: competitor A (link)', state: 'closed', state_reason: 'completed' },
    { body: 'What: y\nWhy: faster', state: 'closed', state_reason: 'not_planned' },
    { body: 'What: z\nWhy: cheaper\nSource: agent', state: 'open' },
  ],
  approvals: 3, sentBack: 1, asks: 2, problems: 5, problemsOpen: 2,
  drillTitle: 'Fire drill 2026-12-22: 5 of 5 planted defects caught, 0 missed; in batches 5 of 5 named, 0 missed; real PRs 3 of 3 stopped, 0 merged',
  scheduled: [{ conclusion: 'success', created_at: 'c' }, { conclusion: 'success', created_at: 'b' }, { conclusion: 'failure', created_at: 'a' }],
  reviewerRuns: 10,
  lastStarts: { 'digest.yml': '2026-12-22T20:43:00Z', 'memory.yml': '2026-12-22T15:00:00Z', 'audit.yml': '2026-12-19T14:00:00Z', 'drill.yml': null },
  now: '2026-12-23T09:00:00Z',
};

describe('exam numbers', () => {
  it('counts proposals, complete ones and what was answered', () => {
    expect(ideaCounts(facts.ideas)).toEqual({ total: 3, complete: 2, taken: 1, declined: 1 });
    expect(ideaCounts([])).toEqual({ total: 0, complete: 0, taken: 0, declined: 0 });
  });
  it('flags a schedule only when it is later than its period plus slack', () => {
    const now = '2026-12-23T09:00:00Z';
    expect(lateSchedules(facts.lastStarts, now)).toEqual({ late: [], never: ['учебная тревога'] });
    // The daily digest: 36 hours is the limit (24 + 12 of slack for GitHub's late starts).
    expect(lateSchedules({ 'digest.yml': '2026-12-21T22:25:00Z' }, now).late).toEqual([]);
    expect(lateSchedules({ 'digest.yml': '2026-12-21T20:00:00Z' }, now).late).toEqual([{ name: 'дайджест', hours: 37 }]);
    expect(lateSchedules({ 'audit.yml': '2026-12-14T08:00:00Z' }, now).late).toEqual([{ name: 'аудит расхождений', hours: 217 }]);
    expect(lateSchedules({}, now)).toEqual({ late: [], never: [] });   // nothing could be read: say nothing
  });
  it('watches only workflow files that exist', () => {
    const files = Object.keys(import.meta.glob('../../.github/workflows/*.yml', { query: '?raw' })).map((f) => f.split('/').pop());
    for (const w of WATCHED) expect(files, w.file).toContain(w.file);
  });
  it('puts the schedule sentence on its own line of row 5, as a warning when something is late', () => {
    const row = (f: Facts) => examRows(f).find((r) => r.n === 5)!;
    expect(row(facts)).toMatchObject({ warn: false, note: 'Ещё ни разу не запускалось по расписанию: учебная тревога' });
    const late = row({ ...facts, lastStarts: { 'digest.yml': '2026-12-21T20:00:00Z' } });
    expect(late).toMatchObject({ warn: true, state: 'partial', note: 'Опаздывает по расписанию: дайджест (последний запуск 37 ч назад)' });
    expect(row({ ...facts, lastStarts: {} }).note).toBeUndefined();
  });
  it('says it in one sentence', () => {
    const now = '2026-12-23T09:00:00Z';
    expect(scheduleLine({ 'digest.yml': '2026-12-22T20:43:00Z', 'memory.yml': '2026-12-22T15:00:00Z' }, now)).toBe('По расписанию запускается вовремя (проверено: 2)');
    expect(scheduleLine({ 'digest.yml': '2026-12-21T20:00:00Z', 'drill.yml': null }, now))
      .toBe('Опаздывает по расписанию: дайджест (последний запуск 37 ч назад). Ещё ни разу не запускалось по расписанию: учебная тревога');
    expect(scheduleLine({}, now)).toBe('');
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
    expect(rows[0].value).toBe('Предложений: 3, из них с источником и обоснованием: 2. Вы ответили на 2: приняли 1, отклонили 1');
    expect(rows[1].state).toBe('none');
    expect(rows[2].value).toContain('15 обращения к вам на 10 изменений (одобрений 3, возвратов 1, просьб 2)');
    expect(rows[3].value).toContain('Записано проблем: 5, открыто: 2');
    expect(rows[4].value).toContain('настоящими PR 3 из 3');
    expect(rows[4].value).toContain('2 успешных запусков подряд');
    expect(rows[5].value).toContain('2,5 запуска ревьюера на изменение, 2,5 ч от открытия до слияния (медиана)');
  });
  it('says so when there is nothing to count yet', () => {
    const rows = examRows({ ...facts, merged: [], ideas: [], drillTitle: null, scheduled: [], lastStarts: {} });
    expect(rows[0].value).toBe('Предложений пока нет');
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
      if (url.includes('search/issues')) {
        const q = decodeURIComponent(url);
        // Old comments name the owner; the second search leaves out what the first has counted.
        if (q.includes('"Approved by Sergey" NOT "Approved by the owner"')) return json({ total_count: 3 });
        return json({ total_count: q.includes('"Approved by the owner"') ? 2 : 1 });
      }
      if (url.includes('labels=idea')) return json(url.includes('a/app') ? [{ body: 'Why: a\nSource: b', state: 'open' }, { body: null, state: 'open', pull_request: {} }] : []);
      if (url.includes('labels=drill')) return json([{ title: 'Fire drill: 5 of 5 planted defects caught', created_at: 'x' }]);
      if (url.includes('audit.yml/runs')) return new Response('no', { status: 403 });
      if (url.includes('drill.yml/runs')) return json({ workflow_runs: [] });
      if (url.includes('.yml/runs?event=schedule')) return json({ workflow_runs: [{ conclusion: 'success', created_at: '2026-12-22T20:43:00Z' }] });
      if (url.includes('ai-review.yml/runs')) return json({ total_count: 7 });
      return json([]);
    });
    const got = await collectFacts(env, f as unknown as typeof fetch);
    expect(got.merged.map((p) => p.number)).toEqual([1, 9]);
    expect(got.ideas).toHaveLength(1);   // the pull request carrying the label is not a proposal
    expect(got.approvals).toBe(10);     // 2 + 3 old ones in each of the two repositories
    expect(got.asks).toBe(2);
    expect(got.reviewerRuns).toBe(14);
    expect(got.drillTitle).toContain('5 of 5');
    // A refused workflow is left out, a workflow with no scheduled run yet is null.
    expect(got.lastStarts).toEqual({ 'digest.yml': '2026-12-22T20:43:00Z', 'memory.yml': '2026-12-22T20:43:00Z', 'drill.yml': null });
    const urls = (f.mock.calls as unknown as [string][]).map((c) => c[0]);
    expect(urls.filter((u) => u.includes('/pulls?')).every((u) => u.includes('base=main'))).toBe(true);
    expect(urls.some((u) => u.includes('a/factory/actions/workflows/digest.yml/runs?event=schedule'))).toBe(true);
  });
});
