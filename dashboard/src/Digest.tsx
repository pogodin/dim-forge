import { useEffect, useState } from 'react';
import type { Digest as DigestData } from '../server/digest';

const when = (iso: string) => new Date(iso).toLocaleDateString('ru-RU', { day: 'numeric', month: 'long' });

/** The latest daily digest or weekly review. Hidden when there is none yet or the API is unreachable. */
export default function Digest({ kind = 'digest', title = 'Что изменилось' }: { kind?: 'digest' | 'weekly' | 'drill'; title?: string }) {
  const [d, setD] = useState<DigestData | null>(null);
  useEffect(() => {
    fetch(`/api/digest?kind=${kind}`, { cache: 'no-store' })
      .then(async (r) => { if (r.ok) setD((await r.json()) as DigestData | null); })
      .catch(() => undefined);
  }, [kind]);
  if (!d) return null;
  return (
    <section className="card">
      <h2>{title} <span className="muted">· {when(d.date)}</span></h2>
      <ul className="digest">{d.lines.map((l, i) => <li key={i}>{l}</li>)}</ul>
      <div className="foot"><a href={d.url}>Подробнее</a></div>
    </section>
  );
}
