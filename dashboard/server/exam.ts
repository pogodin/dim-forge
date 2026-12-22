// Live numbers for "Экзамен фабрики": six questions that say whether the factory works
// (factory/exam.md). Everything is counted from GitHub at request time: pull requests, issues,
// comments left by the dashboard buttons, the latest fire-drill report and scheduled runs.
// A question with no honest number yet says so instead of showing a guess.
import { github, repos, type Env } from './decisions';

/** The factory's first working day: counts start here. */
export const SINCE = '2026-12-20';
/** Head-branch prefix of changes built with no session and no person (the unattended build loop). */
export const UNATTENDED_HEAD = /^ai-build\//;
/** Fire-drill PRs target a throwaway branch and are not product or factory changes. */
const MAIN = 'main';

export interface Pull { number: number; created_at: string; merged_at: string | null; head: { ref: string }; base: { ref: string } }
export interface Run { conclusion: string | null; created_at: string }

export interface Facts {
  /** Pull requests merged into main since SINCE, all repos. */
  merged: Pull[];
  approvals: number;      // "Approved by Sergey" comments (dashboard button)
  sentBack: number;       // "Sent back by Sergey" comments (dashboard button)
  asks: number;           // issues labelled status:needs-sergey, open or closed
  problems: number;       // issues labelled problem
  problemsOpen: number;
  drillTitle: string | null;   // title of the newest fire-drill report
  scheduled: Run[];       // scheduled runs of the daily digest, newest first
  reviewerRuns: number;   // runs of the ai-review workflow since SINCE
}

export type State = 'measured' | 'partial' | 'none';
export interface ExamRow { n: number; question: string; value: string; target: string; state: State }
export interface Exam { since: string; rows: ExamRow[] }

const median = (xs: number[]) => {
  if (!xs.length) return null;
  const s = [...xs].sort((a, b) => a - b);
  return s.length % 2 ? s[(s.length - 1) / 2] : (s[s.length / 2 - 1] + s[s.length / 2]) / 2;
};
const ru = (n: number, digits = 1) => n.toFixed(digits).replace(/\.0$/, '').replace('.', ',');

/** Unattended merges in a row, counted back from the newest merged change. */
export function unattendedStreak(merged: Pull[]): number {
  const newestFirst = [...merged].sort((a, b) => (b.merged_at ?? '').localeCompare(a.merged_at ?? ''));
  let n = 0;
  for (const p of newestFirst) { if (!UNATTENDED_HEAD.test(p.head.ref)) break; n++; }
  return n;
}

/** Days in a row, counted back from the newest scheduled run, on which the scheduled job succeeded. */
export function scheduledStreak(runs: Run[]): number {
  let n = 0;
  for (const r of runs) { if (r.conclusion !== 'success') break; n++; }
  return n;
}

/** "5 of 5 ... real PRs 3 of 3 stopped" out of a drill report title; null when the title has no counts. */
export function drillSummary(title: string | null): string | null {
  if (!title) return null;
  const copy = /(\d+) of (\d+) planted defects caught/.exec(title);
  const batch = /in batches (\d+) of (\d+) named/.exec(title);
  const real = /real PRs (\d+) of (\d+) stopped/.exec(title);
  const parts = [
    copy && `по одному ${copy[1]} из ${copy[2]}`,
    batch && `пачками ${batch[1]} из ${batch[2]}`,
    real && `настоящими PR ${real[1]} из ${real[2]}`,
  ].filter(Boolean);
  return parts.length ? parts.join(', ') : null;
}

export function examRows(f: Facts): ExamRow[] {
  const merged = f.merged.length;
  const unattended = f.merged.filter((p) => UNATTENDED_HEAD.test(p.head.ref)).length;
  const hours = median(f.merged.filter((p) => p.merged_at).map((p) => (Date.parse(p.merged_at!) - Date.parse(p.created_at)) / 3.6e6));
  const clicks = f.approvals + f.sentBack + f.asks;
  const drill = drillSummary(f.drillTitle);
  const streak = scheduledStreak(f.scheduled);
  return [
    { n: 1, question: 'За сколько пустой репозиторий доходит до первого самостоятельного слияния и живого сервера?',
      value: 'Не измерено: продукт пока один и настроен вручную', target: 'Меньше 2 часов, из них меньше 30 минут вашего времени', state: 'none' },
    { n: 2, question: 'Сколько изменений сделано без сессии и без человека?',
      value: `${unattended} из ${merged} влитых; подряд сейчас: ${unattendedStreak(f.merged)}`, target: '10 подряд', state: 'measured' },
    { n: 3, question: 'Сколько вашего внимания стоит одно влитое изменение?',
      value: merged
        ? `${ru(clicks / merged * 10)} обращения к вам на 10 изменений (одобрений ${f.approvals}, возвратов ${f.sentBack}, просьб ${f.asks}). Минуты не измеряются`
        : 'Влитых изменений пока нет',
      target: 'Карточек про саму фабрику вдвое меньше', state: 'partial' },
    { n: 4, question: 'Сколько дефектов находят уже после слияния?',
      value: `Записано проблем: ${f.problems}, открыто: ${f.problemsOpen}. Кто нашёл, человек или проверка, пока не отмечается`,
      target: 'Каждый дефект за 48 часов становится автоматической проверкой', state: 'partial' },
    { n: 5, question: 'Проверяющие всё ещё проверяют?',
      value: `${drill ? `Последняя тревога: ${drill}` : 'Тревог ещё не было'}. Дайджест по расписанию: ${streak} ${streak === 1 ? 'успешный запуск' : 'успешных запусков'} подряд`,
      target: 'Тревоги 5 из 5, включая настоящие PR; 7 дней расписания подряд', state: drill ? 'measured' : 'partial' },
    { n: 6, question: 'Сколько стоит одно влитое изменение?',
      value: merged
        ? `В деньгах не измерено. Косвенно: ${ru(f.reviewerRuns / merged)} запуска ревьюера на изменение${hours === null ? '' : `, ${ru(hours)} ч от открытия до слияния (медиана)`}`
        : 'Влитых изменений пока нет',
      target: 'Известна цена для каждого вида изменений', state: 'partial' },
  ];
}

interface SearchResult { total_count: number }
interface Issue { title: string; created_at: string; pull_request?: unknown }

async function mergedPulls(gh: ReturnType<typeof github>, repo: string): Promise<Pull[]> {
  const out: Pull[] = [];
  for (let page = 1; page <= 5; page++) {
    const batch = await gh<Pull[]>(`repos/${repo}/pulls?state=closed&base=${MAIN}&sort=updated&direction=desc&per_page=100&page=${page}`);
    out.push(...batch.filter((p) => p.merged_at && p.merged_at >= SINCE));
    if (batch.length < 100) break;
  }
  return out;
}

export async function collectFacts(env: Env, f: typeof fetch = fetch): Promise<Facts> {
  const gh = github(env, f);
  const rs = repos(env);
  const count = async (q: string) => (await Promise.all(rs.map((repo) =>
    gh<SearchResult>(`search/issues?q=${encodeURIComponent(`repo:${repo} ${q}`)}&per_page=1`)))).reduce((n, r) => n + r.total_count, 0);
  // The first repository is the factory: drills, the digest schedule and the reviewer's source of truth live there.
  const factory = rs[0];
  const [merged, approvals, sentBack, asks, problems, problemsOpen, drills, scheduled, reviewer] = await Promise.all([
    Promise.all(rs.map((repo) => mergedPulls(gh, repo))).then((x) => x.flat()),
    count(`is:pr in:comments "Approved by Sergey" created:>=${SINCE}`),
    count(`is:pr in:comments "Sent back by Sergey" created:>=${SINCE}`),
    count(`is:issue label:status:needs-sergey created:>=${SINCE}`),
    count(`is:issue label:problem created:>=${SINCE}`),
    count(`is:issue is:open label:problem created:>=${SINCE}`),
    gh<Issue[]>(`repos/${factory}/issues?labels=drill&state=all&sort=created&direction=desc&per_page=1`),
    gh<{ workflow_runs: Run[] }>(`repos/${factory}/actions/workflows/digest.yml/runs?event=schedule&per_page=14`),
    Promise.all(rs.map((repo) => gh<{ total_count: number }>(`repos/${repo}/actions/workflows/ai-review.yml/runs?created=${encodeURIComponent(`>=${SINCE}`)}&per_page=1`)))
      .then((x) => x.reduce((n, r) => n + r.total_count, 0)),
  ]);
  return { merged, approvals, sentBack, asks, problems, problemsOpen, drillTitle: drills[0]?.title ?? null,
    scheduled: scheduled.workflow_runs ?? [], reviewerRuns: reviewer };
}

export async function exam(env: Env, f: typeof fetch = fetch): Promise<Exam> {
  return { since: SINCE, rows: examRows(await collectFacts(env, f)) };
}
