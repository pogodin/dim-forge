// Records a demo of a product: plays a scenario file slowly in a phone-sized browser, shows every tap, and puts
// captions above the picture. The result is an mp4 for the developer (factory/lifecycle.md, section 6). Needs ffmpeg.
// A demo is a scenario file (play.mjs) with one more step, `caption: "text"`, which stays until the next caption.
// Usage: FLOW_READY_ID=REGEX record.mjs --url URL --out FILE.mp4 [--captions FILE.json] demo.yaml
// --captions: the captions in another language, {"text in the demo": "text on the video"}. None may be missing.
import { execFileSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { Player, readFlow, selector } from './play.mjs';

const WIDTH = 390, HEIGHT = 780, SCALE = 2, BAR = 190, MARGIN = 40;
const TYPING_MS = 110;

/** How long a caption needs to be read before the next thing moves. */
export const readingMs = (text) => Math.max(1500, 700 + text.length * 50);

export function captionsOf(steps) {
  return steps.filter((s) => typeof s === 'object' && 'caption' in s).map((s) => String(s.caption));
}

/** Every caption of the demo in the wanted language; an untranslated one is an error, not a mixed video. */
export function translate(captions, table) {
  const missing = table ? captions.filter((c) => !table[c]) : [];
  if (missing.length) throw new Error(`no translation for: ${missing.map((c) => JSON.stringify(c)).join(', ')}`);
  return Object.fromEntries(captions.map((c) => [c, table ? table[c] : c]));
}

/** ffmpeg's list of pictures, each shown until the next one starts. Times are in seconds. */
export function timeline(items, end) {
  const lines = items.map(({ at, file }, i) => `file '${file}'\nduration ${Math.max(0.001, (items[i + 1]?.at ?? end) - at).toFixed(4)}`);
  return `${lines.join('\n')}\nfile '${items.at(-1).file}'\n`;   // ffmpeg ignores the last duration without this line
}

const escape = (t) => t.replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' })[c]);

class Recorder extends Player {
  constructor(context, url, dir, words) { super(context, url); Object.assign(this, { dir, words, frames: [], captions: [] }); }

  async film() {
    const cdp = await this.context.newCDPSession(this.page);
    cdp.on('Page.screencastFrame', ({ data, metadata, sessionId }) => {
      const file = join(this.dir, `f${String(this.frames.length).padStart(6, '0')}.jpg`);
      writeFileSync(file, Buffer.from(data, 'base64'));
      this.frames.push({ at: metadata.timestamp, file });
      cdp.send('Page.screencastFrameAck', { sessionId }).catch(() => {});
    });
    await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 92, maxWidth: WIDTH * SCALE, maxHeight: HEIGHT * SCALE });
  }

  async tap(sel) {
    const e = await this.until(sel, true, 8000);
    await e.scrollIntoViewIfNeeded();
    await this.page.waitForTimeout(250);
    const box = await e.boundingBox();
    const mark = (on) => this.page.evaluate(([x, y, on]) => {
      let d = document.getElementById('__tap');
      if (!d) {
        d = document.createElement('div');
        d.id = '__tap';
        d.style.cssText = 'position:fixed;z-index:2147483647;width:46px;height:46px;margin:-23px 0 0 -23px;border-radius:50%;background:rgba(255,80,0,.45);border:3px solid rgba(255,80,0,.9);box-sizing:border-box;pointer-events:none;opacity:0;transition:opacity .15s';
        document.documentElement.appendChild(d);
      }
      Object.assign(d.style, { left: `${x}px`, top: `${y}px`, opacity: on });
    }, [box.x + box.width / 2, box.y + box.height / 2, on]);
    await mark(1);
    await this.page.waitForTimeout(450);
    await e.click({ timeout: 8000 });
    await mark(0).catch(() => {});   // the tap may have opened another page
    await this.page.waitForTimeout(800);
  }

  async step(cmd, arg, dir) {
    switch (cmd) {
      case 'caption':
        if (!this.page) throw new Error('a caption needs the app: put launchApp first');
        this.captions.push({ at: Date.now() / 1000, text: this.words[arg] });
        return void await this.page.waitForTimeout(readingMs(this.words[arg]));
      case 'launchApp':
        if (this.page) throw new Error('a demo starts the app once');
        await super.step(cmd, arg, dir);
        return void await this.film();
      case 'tapOn': return void await this.tap(selector(arg));
      case 'inputText':
        await this.page.keyboard.type(String(arg), { delay: TYPING_MS });
        return void await this.page.waitForTimeout(500);
      default:
        await super.step(cmd, arg, dir);
        if (cmd === 'pressKey' || cmd === 'back') await this.page.waitForTimeout(500);
    }
  }
}

export async function record(file, { url, out, table }) {
  const flow = readFlow(file);
  const words = translate(captionsOf(flow.steps), table);
  if (!Object.keys(words).length) throw new Error(`${file} has no captions: a demo explains what it shows`);
  const dir = mkdtempSync(join(tmpdir(), 'record-'));
  const { chromium } = await import('playwright'); // the product's own copy
  const browser = await chromium.launch(process.env.PW_CHROMIUM ? { executablePath: process.env.PW_CHROMIUM } : {});
  try {
    const context = await browser.newContext({ viewport: { width: WIDTH, height: HEIGHT }, deviceScaleFactor: SCALE, isMobile: true, hasTouch: true });
    const r = new Recorder(context, url, dir, words);
    try { await r.run(flow.steps, dirname(file)); } catch (e) {
      const shot = `${out}.failed.png`;
      mkdirSync(dirname(resolve(out)), { recursive: true });
      await r.page?.screenshot({ path: shot }).catch(() => {});
      throw new Error(`${e.message} (the screen at that moment: ${shot})`, { cause: e });
    }
    const end = Date.now() / 1000;
    if (!r.frames.length) throw new Error('the browser sent no pictures');
    const W = WIDTH * SCALE + 2 * MARGIN;
    const page = await browser.newPage({ viewport: { width: W, height: BAR } });
    const bars = [];
    // Until the first caption the bar is empty.
    for (const [i, c] of [{ at: r.frames[0].at, text: '' }, ...r.captions].entries()) {
      await page.setContent(`<body style="margin:0;height:${BAR}px;background:#111827;color:#fff;font:600 40px/1.25 Inter,Roboto,Arial,sans-serif;display:flex;align-items:center;justify-content:center;text-align:center;padding:0 40px;box-sizing:border-box">${escape(c.text)}</body>`);
      bars.push({ at: c.at, file: join(dir, `c${i}.png`) });
      await page.screenshot({ path: bars[i].file });
    }
    writeFileSync(join(dir, 'frames.txt'), timeline(r.frames, end));
    writeFileSync(join(dir, 'captions.txt'), timeline(bars, end));
    mkdirSync(dirname(resolve(out)), { recursive: true });
    const seconds = end - r.frames[0].at;
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', join(dir, 'frames.txt'), '-f', 'concat', '-safe', '0', '-i', join(dir, 'captions.txt'),
      '-filter_complex', `[0]fps=30,scale=${WIDTH * SCALE}:${HEIGHT * SCALE},pad=${W}:${HEIGHT * SCALE + BAR + MARGIN}:${MARGIN}:${BAR}:color=0x111827[a];[1]fps=30[c];[a][c]overlay=0:0,format=yuv420p`,
      '-t', seconds.toFixed(2), '-c:v', 'libx264', '-crf', '20', '-preset', 'fast', '-movflags', '+faststart', out], { stdio: ['ignore', 'inherit', 'inherit'] });
    return { out, seconds: Math.round(seconds), captions: r.captions.length };
  } finally {
    await browser.close();
    rmSync(dir, { recursive: true, force: true });
  }
}

if (import.meta.main) {
  const args = process.argv.slice(2);
  const option = (name) => (args.includes(name) ? args.splice(args.indexOf(name), 2)[1] : undefined);
  const url = option('--url'), out = option('--out'), captions = option('--captions');
  if (!url || !out || args.length !== 1 || !process.env.FLOW_READY_ID) {
    console.error('usage: FLOW_READY_ID=REGEX record.mjs --url URL --out FILE.mp4 [--captions FILE.json] demo.yaml'); process.exit(2);
  }
  try {
    const r = await record(args[0], { url, out, table: captions && JSON.parse(readFileSync(captions, 'utf8')) });
    console.log(`${r.out}: ${r.seconds} s, ${r.captions} captions`);
  } catch (e) { console.error(`error: ${e.message}`); process.exit(1); }
}
