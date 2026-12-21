import { useEffect, useRef, useState } from 'react';
import doc from '../../docs/design/factory-operating-model.md?raw';
import { extractDiagrams, TITLES, type Diagram } from './diagrams';

const DOC_URL = 'https://github.com/pogodin/dim-forge/blob/main/docs/design/factory-operating-model.md';
const diagrams = extractDiagrams(doc);

// Mermaid is large, so it loads only when a diagram is first opened.
let mermaidReady: Promise<typeof import('mermaid').default> | undefined;
const loadMermaid = () =>
  (mermaidReady ??= import('mermaid').then(({ default: m }) => {
    m.initialize({ startOnLoad: false, theme: 'neutral', securityLevel: 'strict', flowchart: { useMaxWidth: false } });
    return m;
  }));

function Chart({ diagram, id }: { diagram: Diagram; id: string }) {
  const box = useRef<HTMLDivElement>(null);
  const [err, setErr] = useState('');
  useEffect(() => {
    let alive = true;
    loadMermaid()
      .then((m) => m.render(id, diagram.code))
      .then(({ svg }) => { if (alive && box.current) box.current.innerHTML = svg; })
      .catch((e: Error) => { if (alive) setErr(e.message); });
    return () => { alive = false; };
  }, [diagram.code, id]);
  if (err) return <p className="error">Не удалось нарисовать диаграмму: {err}</p>;
  return <div className="chart" ref={box}><span className="muted">Рисую…</span></div>;
}

/** "Карта": the factory's diagrams, drawn from the same Markdown that agents maintain. */
export default function Map() {
  const [open, setOpen] = useState<Set<number>>(() => new Set([0]));
  if (diagrams.length === 0) return null;
  const toggle = (i: number, isOpen: boolean) =>
    setOpen((prev) => { const next = new Set(prev); if (isOpen) next.add(i); else next.delete(i); return next; });
  return (
    <section className="card">
      <h2>Карта: как устроена фабрика</h2>
      <p className="muted">Диаграммы берутся из документа в репозитории и меняются вместе с ним. Нажмите на название, чтобы раскрыть.</p>
      {diagrams.map((d, i) => (
        <details className="map" key={d.id} open={open.has(i)} onToggle={(e) => toggle(i, e.currentTarget.open)}>
          <summary>{TITLES[d.id] ?? d.id}</summary>
          {open.has(i) && <Chart diagram={d} id={`map-${i}`} />}
        </details>
      ))}
      <div className="foot"><a href={DOC_URL}>Полное описание (на английском)</a></div>
    </section>
  );
}
