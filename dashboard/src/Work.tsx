import { useEffect, useState } from 'react';
import type { Work as Item, WorkState } from '../server/work';
import type { Status } from './status';

const STATE: Record<WorkState, string> = {
  decision: 'ждёт вашего решения', 'sent-back': 'вы вернули, агент дорабатывает',
  fixing: 'ревьюер вернул, агент дорабатывает', review: 'на AI-ревью',
};
const day = (iso: string) => new Date(iso).toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' }).replace('.', '');
const product = (repo: string) => repo.split('/')[1];
const PRODUCT: Record<string, string> = { 'dim-forge': 'Фабрика', 'gym-tracker': 'Gym Tracker' };

/**
 * "Сейчас делается": the open pull requests, read live, so the list cannot go stale.
 * The written list from status.json is shown only while the live one is unreachable.
 */
export default function Work({ fallback }: { fallback: Status['inProgress'] }) {
  const [live, setLive] = useState<Item[] | null>(null);
  useEffect(() => {
    fetch('/api/work')
      .then(async (r) => { if (r.ok) { const v = (await r.json()) as Item[]; if (Array.isArray(v)) setLive(v); } })
      .catch(() => undefined);
  }, []);
  if (!live) {
    return (
      <section className="card">
        <h2>Сейчас делается</h2>
        {fallback.length === 0 && <p className="muted">Агенты сейчас ничего не делают.</p>}
        {fallback.map((w, i) => (
          <div className="li" key={i}>
            <span className={w.idle ? 'dot idle' : 'dot'} aria-hidden="true" />
            <div className="grow"><strong>{w.title}</strong>{w.detail && <div className="muted">{w.detail}</div>}</div>
            {w.since && <span className="muted nowrap">{w.since}</span>}
          </div>
        ))}
      </section>
    );
  }
  const work = live.filter((w) => !w.update), updates = live.filter((w) => w.update);
  return (
    <section className="card">
      <h2>Сейчас делается <span className="muted">· обновляется само</span></h2>
      {work.length === 0 && <p className="muted">Незаконченных изменений нет: всё начатое уже принято.</p>}
      {work.map((w) => (
        <div className="li" key={`${w.repo}#${w.number}`}>
          <span className={w.state === 'decision' ? 'dot warn' : 'dot'} aria-hidden="true" />
          <div className="grow">
            {w.text ? <strong>{w.text}</strong> : <span className="muted">Автор не описал это изменение по-русски</span>}
            <div className={w.state === 'decision' ? 'work-you' : 'muted'}>
              {PRODUCT[product(w.repo)] ?? product(w.repo)} · {STATE[w.state]} · <a href={w.url} target="_blank" rel="noreferrer">№ {w.number}</a>
            </div>
          </div>
          <span className="muted nowrap">{day(w.since)}</span>
        </div>
      ))}
      {updates.length > 0 && <p className="muted">И обновления зависимостей: {updates.length}.</p>}
    </section>
  );
}
