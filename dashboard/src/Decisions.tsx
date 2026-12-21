import { useEffect, useState } from 'react';
import type { PendingDecision } from '../server/decisions';

const ROWS: [keyof PendingDecision['decision'], string][] = [
  ['before_ru', 'Было'],
  ['after_ru', 'Стало'],
  ['why_ru', 'Зачем'],
  ['tradeoffs_ru', 'Trade-offs'],
  ['alternatives_ru', 'Альтернативы'],
];

/** Russian text for Sergey, falling back to the English field GitHub shows. */
const ru = (d: PendingDecision, k: string) =>
  (d.decision as Record<string, string | undefined>)[k] || (d.decision as Record<string, string | undefined>)[k.replace(/_ru$/, '')];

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

function Card({ d, returned, onChanged }: { d: PendingDecision; returned: boolean; onChanged: (action: 'approve' | 'send-back') => void }) {
  // 'approved' comes from the server too, so the state survives a reload.
  const [state, setState] = useState<'idle' | 'sending' | 'approved' | 'returning' | 'returned'>(returned ? 'returned' : d.approved ? 'approved' : 'idle');
  const [back, setBack] = useState(false);
  const [reason, setReason] = useState('');
  const [err, setErr] = useState('');
  useEffect(() => { if (d.approved) setState('approved'); }, [d.approved]);

  const act = async (action: 'approve' | 'send-back') => {
    setErr('');
    setState(action === 'approve' ? 'sending' : 'returning');
    try {
      await post({ repo: d.repo, pr: d.pr, sha: d.sha, action, reason });
      setState(action === 'approve' ? 'approved' : 'returned');
      onChanged(action);
    } catch (e) {
      setErr((e as Error).message);
      setState('idle');
    }
  };
  const busy = state === 'sending' || state === 'returning';
  const finished = state === 'approved' || state === 'returned';

  return (
    <div className={finished ? 'decision done' : 'decision'}>
      <strong>{d.decision.title_ru || d.decision.title || d.prTitle}</strong>
      {!finished && (
        <dl>
          {ROWS.filter(([k]) => ru(d, k)).map(([k, label]) => (
            <div key={k}><dt>{label}</dt><dd>{ru(d, k)}</dd></div>
          ))}
        </dl>
      )}
      {!finished && d.summary && <div className="muted">Качество кода: {d.summary}</div>}
      {!finished && back && (
        <textarea value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Что не так и что сделать иначе" rows={3} disabled={busy} />
      )}
      <div className="actions">
        {state === 'approved' && <span className="status ok">✓ Вы одобрили. Смержится само, когда пройдут проверки</span>}
        {state === 'returned' && <span className="status">↩ Вернули агенту на доработку</span>}
        {!finished && !back && (
          <>
            <button className="btn primary" disabled={busy} onClick={() => void act('approve')}>{state === 'sending' ? 'Одобряю…' : 'Одобрить'}</button>
            <button className="btn" disabled={busy} onClick={() => setBack(true)}>Вернуть</button>
          </>
        )}
        {!finished && back && (
          <>
            <button className="btn primary" disabled={busy || !reason.trim()} onClick={() => void act('send-back')}>{state === 'returning' ? 'Отправляю…' : 'Отправить агенту'}</button>
            <button className="btn" disabled={busy} onClick={() => setBack(false)}>Отмена</button>
          </>
        )}
        <a className="muted" href={d.url}>{d.repo.split('/')[1]} #{d.pr}</a>
      </div>
      {err && <div className="error">Не получилось: {err}</div>}
    </div>
  );
}

export default function Decisions() {
  const [load, setLoad] = useState<Load>({ state: 'loading' });
  const refresh = () =>
    fetch('/api/decisions', { cache: 'no-store' })
      .then(async (r) => {
        if (!r.ok) throw new Error(`Ошибка ${r.status}`);
        setLoad({ state: 'ok', items: (await r.json()) as PendingDecision[] });
      })
      .catch((e: Error) => setLoad((prev) => (prev.state === 'ok' ? prev : { state: 'error', msg: e.message })));
  useEffect(() => {
    void refresh();
    // Merged PRs drop off by themselves: re-check when the tab comes back and every minute.
    const onFocus = () => { if (document.visibilityState === 'visible') void refresh(); };
    document.addEventListener('visibilitychange', onFocus);
    const t = setInterval(onFocus, 60_000);
    return () => { document.removeEventListener('visibilitychange', onFocus); clearInterval(t); };
  }, []);

  // Keep a card on screen after "send back" even though the server no longer lists it, so the result stays visible.
  const [gone, setGone] = useState<Record<string, PendingDecision>>({});
  const items = load.state === 'ok' ? load.items : [];
  const shown = [...items, ...Object.values(gone).filter((g) => !items.some((d) => d.repo === g.repo && d.pr === g.pr))];
  const waiting = items.filter((d) => !d.approved).length;

  return (
    <section className="card attention">
      <h2>Нужно ваше решение{waiting > 0 ? ` (${waiting})` : ''}</h2>
      {load.state === 'loading' && <p className="muted">Загружаю…</p>}
      {load.state === 'error' && <p className="muted">Не удалось загрузить решения ({load.msg}).</p>}
      {load.state === 'ok' && shown.length === 0 && <p className="muted">Решений не ждёт. Всё остальное мержится само.</p>}
      {shown.map((d) => (
        <Card key={`${d.repo}#${d.pr}@${d.sha}`} d={d} returned={gone[`${d.repo}#${d.pr}`]?.sha === d.sha} onChanged={(action) => { if (action === 'send-back') setGone((g) => ({ ...g, [`${d.repo}#${d.pr}`]: d })); void refresh(); }} />
      ))}
    </section>
  );
}
