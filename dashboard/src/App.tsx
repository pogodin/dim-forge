import raw from '../../factory/status.json';
import Decisions from './Decisions';
import { formatUpdated, progress, validate, type Status } from './status';

const STAGE: Record<Status['plan'][number]['status'], { label: string; cls: string }> = {
  done: { label: 'Готово', cls: 'tag ok' },
  active: { label: 'Идёт', cls: 'tag info' },
  next: { label: 'Следующий', cls: 'tag info' },
  waiting: { label: 'Ждёт', cls: 'tag grey' },
};

export default function App() {
  let s: Status;
  try {
    s = validate(raw);
  } catch (e) {
    return <main className="page"><p className="error">{(e as Error).message}</p></main>;
  }
  const p = progress(s.plan);

  return (
    <main className="page">
      <header className="head">
        <div className="stack">
          <span className="muted">dim-forge · обновлено {formatUpdated(s.updated)}</span>
          <h1>{s.title}</h1>
          <span className="goal">{s.goal}</span>
        </div>
        <div className="kpis">
          <div className="card kpi">
            <div className="muted">Сделано по плану</div>
            <div className="big">{p.done} из {p.total} этапов</div>
            <div className="bar"><div style={{ width: `${p.percent}%` }} /></div>
          </div>
          <div className="card kpi">
            <div className="muted">Ожидаемый результат</div>
            <div className="big">{s.eta}</div>
            {s.etaNote && <div className="muted">{s.etaNote}</div>}
          </div>
        </div>
      </header>

      <Decisions />

      <section className="card attention">
        <h2>Где нужно ваше участие</h2>
        {s.needsYou.length === 0 && <p className="muted">Сейчас от вас ничего не нужно.</p>}
        {s.needsYou.map((n, i) => (
          <div className="li" key={i}>
            <span className={n.now ? 'tag now' : i < 3 ? 'tag soon' : 'tag grey'}>{n.when}</span>
            <div className="grow"><strong>{n.title}</strong>{n.detail && <div className="muted">{n.detail}</div>}</div>
            {n.time && <span className="muted nowrap">{n.time}</span>}
          </div>
        ))}
      </section>

      <section className="card">
        <h2>План и где мы сейчас</h2>
        <div className="scroll">
          <table className="tbl">
            <thead><tr><th className="w-when">Когда</th><th>Этап</th><th className="w-who">Кто делает</th><th className="w-st">Статус</th></tr></thead>
            <tbody>
              {s.plan.map((st, i) => (
                <tr key={i} className={st.status === 'next' || st.status === 'active' ? 'current' : ''}>
                  <td>{st.when}</td>
                  <td><strong>{st.title}</strong>{st.detail && <div className="muted">{st.detail}</div>}</td>
                  <td>{st.who}</td>
                  <td><span className={STAGE[st.status].cls}>{STAGE[st.status].label}{st.status === 'done' && st.doneOn ? ` ${st.doneOn}` : ''}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <div className="two">
        <section className="card">
          <h2>Сейчас делается</h2>
          {s.inProgress.length === 0 && <p className="muted">Агенты сейчас ничего не делают.</p>}
          {s.inProgress.map((w, i) => (
            <div className="li" key={i}>
              <span className={w.idle ? 'dot idle' : 'dot'} aria-hidden="true" />
              <div className="grow"><strong>{w.title}</strong>{w.detail && <div className="muted">{w.detail}</div>}</div>
              {w.since && <span className="muted nowrap">{w.since}</span>}
            </div>
          ))}
        </section>
        <section className="card">
          <h2>Сделано</h2>
          {s.done.map((d, i) => (
            <div className="li" key={i}><span className="muted date">{d.date}</span><div className="grow">{d.text}</div></div>
          ))}
        </section>
      </div>

      <section className="card">
        <h2>Принятые решения</h2>
        {s.decisions.map((d, i) => (
          <div className="li" key={i}>
            <span className={d.status === 'accepted' ? 'tag ok' : 'tag warn'}>{d.status === 'accepted' ? 'Принято' : 'Предложено'}</span>
            <div className="grow">
              <strong>{d.link ? <a href={d.link}>{d.title}</a> : d.title}</strong>
              <div className="muted">{[d.detail, d.date].filter(Boolean).join(' ')}</div>
            </div>
          </div>
        ))}
      </section>

      {s.techLink && <div className="foot"><a href={s.techLink}>Технические детали (для разработчика)</a></div>}
    </main>
  );
}
