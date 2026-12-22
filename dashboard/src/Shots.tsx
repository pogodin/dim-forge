import { useEffect, useRef, useState } from 'react';
import type { Decision } from '../server/decisions';
import { SHOTS_BRANCH, type Picture, type Region, type ScreenShot, type Shots as ShotsData } from '../server/shots';
import { shotText } from './shotText';

type Side = 'before' | 'after';
const LABEL: Record<Side, string> = { before: 'Было', after: 'Станет' };
const SHOWN = 3;

function Framed({ src, alt, pic, regions }: { src: string; alt: string; pic: Picture; regions: Region[] }) {
  return (
    <span className="framed">
      <img src={src} alt={alt} width={pic.width} height={pic.height} loading="lazy" />
      {regions.map((r, i) => (
        <span key={i} className="frame" aria-hidden="true" style={{ left: `${r.x * 100}%`, top: `${r.y * 100}%`, width: `${r.w * 100}%`, height: `${r.h * 100}%` }} />
      ))}
    </span>
  );
}

function Pair({ s, d, url }: { s: ScreenShot; d: Decision; url: (file: string) => string }) {
  const { title, change } = shotText(d, s);
  const [zoom, setZoom] = useState<Side | null>(null);
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    if (zoom && !dialog.current?.open) dialog.current?.showModal();
    if (!zoom && dialog.current?.open) dialog.current.close();
  }, [zoom]);
  const sides: Side[] = ['before', 'after'];
  const big = zoom && s[zoom];
  return (
    <figure className="pair">
      <strong>{title}</strong>
      <div className="pair-sides">
        {sides.map((side) => {
          const pic = s[side];
          return (
            <div key={side} className="pair-side">
              <span className={`pair-label ${side}`}>{LABEL[side]}</span>
              {pic
                ? <button type="button" className="pair-open" aria-label={`${title}, ${LABEL[side].toLowerCase()}: открыть крупно`} onClick={() => setZoom(side)}><Framed src={url(pic.file)} alt={`${title}, ${LABEL[side].toLowerCase()}`} pic={pic} regions={s.regions} /></button>
                : <span className="pair-none">{side === 'before' ? 'Такого экрана не было' : 'Экран убран'}</span>}
            </div>
          );
        })}
      </div>
      <figcaption><strong>Что поменялось: </strong>{change}</figcaption>
      <dialog ref={dialog} className="zoom" onClose={() => setZoom(null)} onClick={(e) => { if (e.target === dialog.current) setZoom(null); }}>
        <div className="zoom-bar">
          {sides.filter((side) => s[side]).map((side) => <button key={side} type="button" className={zoom === side ? 'btn on' : 'btn'} aria-pressed={zoom === side} onClick={() => setZoom(side)}>{LABEL[side]}</button>)}
          <button type="button" className="btn close" onClick={() => setZoom(null)}>Закрыть</button>
        </div>
        {big && <Framed src={url(big.file)} alt={title} pic={big} regions={s.regions} />}
      </dialog>
    </figure>
  );
}

/** Before/after pictures of the screens a pull request changes, side by side, with words under each pair. */
export default function Shots({ shots, repo, d }: { shots: ShotsData; repo: string; d: Decision }) {
  if (shots.state === 'missing') return <p className="muted">Здесь меняется интерфейс, но снимков «было» и «станет» пока нет. Они появятся, когда закончится съёмка для этого PR.</p>;
  const url = (file: string) => `/api/file?${new URLSearchParams({ repo, ref: SHOTS_BRANCH, path: `${shots.dir}/${file}` })}`;
  const pair = (s: ScreenShot) => <Pair key={s.name} s={s} d={d} url={url} />;
  // Dark twins repeat the light screen, so they go last.
  const screens = [...shots.screens].sort((a, b) => Number(a.name.endsWith('-dark')) - Number(b.name.endsWith('-dark')));
  const rest = screens.slice(SHOWN);
  return (
    <div className="shots">
      {screens.slice(0, SHOWN).map(pair)}
      {rest.length > 0 && <details><summary>Другие экраны, которые поменялись: {rest.length}</summary><div className="shots">{rest.map(pair)}</div></details>}
    </div>
  );
}
