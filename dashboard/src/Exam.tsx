import { useEffect, useState } from 'react';
import type { Exam as ExamData, State } from '../server/exam';

const MARK: Record<State, string> = { measured: 'измеряется', partial: 'измеряется частично', none: 'не измеряется' };
const since = (iso: string) => new Date(iso).toLocaleDateString('ru-RU', { day: 'numeric', month: 'long' });

/** Six questions that say whether the factory works, with live numbers. Hidden when the API is unreachable. */
export default function Exam() {
  const [d, setD] = useState<ExamData | null>(null);
  useEffect(() => {
    fetch('/api/exam')
      .then(async (r) => { if (r.ok) { const v = (await r.json()) as ExamData; if (v.rows) setD(v); } })
      .catch(() => undefined);
  }, []);
  if (!d) return null;
  return (
    <section className="card">
      <h2>Экзамен фабрики <span className="muted">· с {since(d.since)}</span></h2>
      <ol className="exam">
        {d.rows.map((r) => (
          <li key={r.n} value={r.n}>
            <div className="exam-q">{r.question}</div>
            <div>{r.value} <span className={`muted exam-${r.state}`}>· {MARK[r.state]}</span></div>
            {r.note && <div className={r.warn ? 'exam-warn' : 'muted'}>{r.warn ? '⚠ ' : ''}{r.note}</div>}
            <div className="muted">Цель на месяц: {r.target}</div>
          </li>
        ))}
      </ol>
    </section>
  );
}
