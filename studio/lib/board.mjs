// Раскадровка до полного рендера (координатор 26.11.2026: правок владельца на сцену <= 0,5; лист раскадровки <= 2 минуты
// после правки плана). По плану сцены движок рисует один кадр на план (середина плана; --three: 15, 50 и 85%) без ролика
// (render-blocky --stills, 960x540), студия складывает их листом раскадровки и отдаёт кадры модели (lib/oaicheck.mjs);
// аниматор правит план до рендера. Отпечаток раскадровки — кусок плана сцены (её планы, реплики, подписи): правка плана
// сцены делает раскадровку устаревшей.
import fs from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { DATA, SERIES, STUDIO, readJson, writeJsonAtomic, statSafe, fileUrl } from './common.mjs';
import { openaiEnabled } from './oaicheck.mjs';

export const BOARDS = path.join(DATA, 'boards');
const W = 480, H = 270, PAD = 4, LABEL = 20, COLS = 4;
const FONT_DIR = path.join(STUDIO, 'fonts'), FONT = 'DejaVuSans-Bold.ttf';
const sha = (s) => createHash('sha256').update(s).digest('hex').slice(0, 16);
const r3 = (x) => Math.round(x * 1000) / 1000;
const durs = (plan) => (plan.shots || []).map((s) => Number(s.dur) || 0);

function sliceSig(plan, s) {
  const inside = (t) => t >= s.t0 - 1e-6 && t < s.t1 - 1e-6;
  const shots = (plan.shots || []).slice((s.shot0 || 1) - 1, s.shot1 || 0);
  const lines = (plan.lines || []).filter((l) => inside(l.t)).map((l) => ({ ...l, t: r3(l.t - s.t0) }));
  const caps = (plan.captions || []).filter((c) => inside(c.t0)).map((c) => ({ ...c, t0: r3(c.t0 - s.t0), t1: r3(c.t1 - s.t0) }));
  return sha(JSON.stringify({ shots, lines, caps }));
}

/** что рисовать для раскадровки сцены: { key, plan, lib, at: [секунды плана], shots: [{ n, film, t }], sig } или null */
export function boardTarget(key, { three = false } = {}) {
  const [film, id] = String(key).split('/');
  const filmPlan = path.join(SERIES, film, 'render', 'film.json');
  const qs = three ? [0.15, 0.5, 0.85] : [0.5];
  if (fs.existsSync(filmPlan)) {
    // фильм с планом (эпизод 1): кадры сцены из общего плана, по секундам её планов
    const plan = readJson(filmPlan, null), s = plan?._scenes?.find((x) => x.id === id);
    if (!s) return null;
    const d = durs(plan), start = []; let t = 0;
    for (const x of d) { start.push(t); t += x; }
    const shots = [];
    for (let i = (s.shot0 || 1) - 1, k = 0; i <= (s.shot1 || 0) - 1 && i < d.length; i++, k++) for (const q of qs) shots.push({ n: k + 1, film: i + 1, t: r3(start[i] + d[i] * q), q });
    return { key, film, id, title: s.title || id, plan: filmPlan, lib: path.join(SERIES, 'tests', 'town', 'lib'), at: shots.map((x) => x.t), shots, sig: sliceSig(plan, s), t0: s.t0 };
  }
  const planFile = path.join(SERIES, film, 'scenes', id, 'plan.json'), plan = readJson(planFile, null);
  if (!plan) return null;
  const d = durs(plan), shots = []; let t = 0;
  d.forEach((x, i) => { for (const q of qs) shots.push({ n: i + 1, film: null, t: r3(t + x * q), q }); t += x; });
  return { key, film, id, title: plan.title || id, plan: planFile, lib: path.join(SERIES, film, 'lib'), at: shots.map((x) => x.t), shots, sig: sha(fs.readFileSync(planFile)), t0: 0 };
}

export const boardFiles = (key) => { const [film, id] = String(key).split('/'); const dir = path.join(BOARDS, film); return { dir, image: path.join(dir, `${id}.jpg`), meta: path.join(dir, `${id}.json`), frames: path.join(dir, `${id}.frames`), ai: path.join(dir, `${id}.ai.json`) }; };

/** сложить кадры раскадровки листом: строки по COLS кадров, подпись «план N, секунда» */
export function composeBoard(tg, files) {
  const f = boardFiles(tg.key);
  const rows = Math.ceil(files.length / COLS), cw = COLS * (W + PAD) + PAD, rh = H + LABEL + PAD;
  let chain = `color=c=0x202020:s=${cw}x${rows * rh + PAD}:d=1[bg]`, last = 'bg';
  const inputs = [];
  files.forEach((file, i) => {
    const r = Math.floor(i / COLS), c = i % COLS, x = PAD + c * (W + PAD), y = PAD + r * rh + LABEL;
    inputs.push('-i', file);
    chain += `;[${i}:v]scale=${W}:${H}[s${i}];[${last}][s${i}]overlay=${x}:${y}[o${i}]`; last = `o${i}`;
    const s = tg.shots[i];
    const text = `план ${s.n}${s.film ? ` (${s.film} в фильме)` : ''}   ${(s.t - tg.t0).toFixed(1)} с`.replace(/[\\:']/g, (m) => `\\${m}`);
    chain += `;[${last}]drawtext=fontfile=${FONT}:text='${text}':x=${x + 2}:y=${PAD + r * rh + 2}:fontsize=14:fontcolor=white[t${i}]`; last = `t${i}`;
  });
  const out = path.join(f.dir, `.${tg.id}.${process.pid}.jpg`);
  execFileSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', ...inputs, '-filter_complex', chain, '-map', `[${last}]`, '-frames:v', '1', '-q:v', '4', out], { windowsHide: true, stdio: 'ignore', timeout: 300000, cwd: FONT_DIR, maxBuffer: 1 << 26 });
  fs.renameSync(out, f.image);
}

/** состояние раскадровки сцены: { state: none|stale|fresh, meta, ai, url } */
export function boardState(key) {
  const f = boardFiles(key), meta = readJson(f.meta, null), st = statSafe(f.image);
  let tg = null; try { tg = boardTarget(key, { three: !!meta?.three }); } catch { /* */ }
  if (!meta || !st) return { key, state: 'none', stateRu: 'раскадровки нет', target: !!tg };
  const fresh = !!tg && meta.sig === tg.sig;
  const ai = openaiEnabled() ? readJson(f.ai, null) : null;   // проверка моделью выключена: прежние отчёты не показываются
  return { key, state: fresh ? 'fresh' : 'stale', stateRu: fresh ? 'раскадровка по нынешнему плану' : 'план изменён после раскадровки', meta, url: fileUrl(f.image, st.mtimeMs), ai: ai && ai.sig === meta.sig && (ai.errors?.length || 0) <= 0.2 * Math.max(1, ai.frames || 0) ? ai : null };
}
