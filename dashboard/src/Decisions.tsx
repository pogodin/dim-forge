import { useEffect, useState } from 'react';
import type { PendingDecision } from '../server/decisions';

const ROWS: [keyof PendingDecision['decision'], string][] = [
  ['before_ru', 'Было'],
  ['after_ru', 'Стало'],
  ['why_ru', 'Зачем'],
  ['tradeoffs_ru', 'Trade-offs'],
  ['alternatives_ru', 'Альтернативы'],
];

type Load = { state: 'loading' } | { state: 'error'; msg: string } | { state: 'ok'; items: PendingDecision[] };

async function post(body: object) {
  const res = await fetch('/api/decide', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Dim-Forge': '1' },
    body: JSON.stringify(body),
  });
  const j = (await res.json().catch(() => ({}))) as { error?: string };
  if (!res.ok) throw new Error(j.error ?? `Ошибка ${res.status}`);
}

function Card({ d, onDone }: { d: PendingDecision; onDone: (msg: string) => void }) {
  const [busy, setBusy] = useState(false);
  const [back, setBack] = useState(false);
  const [reason, setReason] = useState('');
  const [err, setErr] = useState('');
  const act = async (action: 'approve' | 'send-back') => {
    setBusy(true); setErr('');
    try {
      await post({ repo: d.repo, pr: d.pr, sha: d.sha, action, reason });
      onDone(action === 'approve' ? 'Одобрено. Смержится само после проверок.' : 'Вернули агенту с вашим комментарием.');
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="decision">
      <strong>{d.decision.title_ru || d.prTitle}</strong>
      <dl>
        {ROWS.filter(([k]) => d.decision[k]).map(([k, label]) => (
          <div key={k}><dt>{label}</dt><dd>{d.decision[k]}</dd></div>
        ))}
      </dl>
      {d.summary && <div className="muted">Качество кода: {d.summary}</div>}
      {back && (
        <textarea value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Что не так и что сделать иначе" rows={3} />
      )}
      <div className="actions">
        {!back && <button className="btn primary" disabled={busy} onClick={() => act('approve')}>Одобрить</button>}
        {!back && <button className="btn" disabled={busy} onClick={() => setBack(true)}>Вернуть</button>}
        {back && <button className="btn primary" disabled={busy || !reason.trim()} onClick={() => act('send-back')}>Отправить агенту</button>}
        {back && <button className="btn" disabled={busy} onClick={() => setBack(false)}>Отмена</button>}
        <a className="muted" href={d.url}>{d.repo.split('/')[1]} #{d.pr}</a>
      </div>
      {err && <div className="error">{err}</div>}
    </div>
  );
}

export default function Decisions() {
  const [load, setLoad] = useState<Load>({ state: 'loading' });
  const [notes, setNotes] = useState<string[]>([]);
  const refresh = () =>
    fetch('/api/decisions', { cache: 'no-store' })
      .then(async (r) => {
        if (!r.ok) throw new Error(`Ошибка ${r.status}`);
        setLoad({ state: 'ok', items: (await r.json()) as PendingDecision[] });
      })
      .catch((e: Error) => setLoad({ state: 'error', msg: e.message }));
  useEffect(() => { void refresh(); }, []);

  return (
    <section className="card attention">
      <h2>Нужно ваше решение</h2>
      {load.state === 'loading' && <p className="muted">Загружаю…</p>}
      {load.state === 'error' && <p className="muted">Не удалось загрузить решения ({load.msg}).</p>}
      {load.state === 'ok' && load.items.length === 0 && <p className="muted">Решений не ждёт. Всё остальное мержится само.</p>}
      {notes.map((n, i) => <p key={i} className="ok-note">{n}</p>)}
      {load.state === 'ok' && load.items.map((d) => (
        <Card key={`${d.repo}#${d.pr}`} d={d} onDone={(msg) => { setNotes((n) => [...n, `${d.decision.title_ru || d.prTitle}: ${msg}`]); void refresh(); }} />
      ))}
    </section>
  );
}
