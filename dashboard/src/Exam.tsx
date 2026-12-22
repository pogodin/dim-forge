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
      <div className="scroll">
        <table className="tbl exam">
          <thead><tr><th>Вопрос</th><th>Сейчас</th><th>Цель на месяц</th></tr></thead>
          <tbody>
            {d.rows.map((r) => (
              <tr key={r.n}>
                <td><b>{r.n}.</b> {r.question}</td>
                <td>{r.value}<div className={`muted exam-${r.state}`}>{MARK[r.state]}</div></td>
                <td className="muted">{r.target}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
