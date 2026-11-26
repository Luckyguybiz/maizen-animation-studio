// Живая сцена без рендера: список планов серии, библиотека мира для плана, поток-вычислитель кадров (stage-worker.mjs),
// слежка за plan.json (перезагрузка за доли секунды, место в сцене сохраняется), раздача кода рисования движка
// странице (/engine/...: TypeScript без типов на лету, three из node_modules), как это делает cartoon-studio.ts движка.
import fs from 'node:fs';
import path from 'node:path';
import { Worker } from 'node:worker_threads';
import { stripTypeScriptTypes } from 'node:module';
import { SERIES, ENGINE, DATA, fileUrl, statSafe, isInside } from './common.mjs';
import { loadAgents } from './agents.mjs';

const natural = (a, b) => a.localeCompare(b, 'ru', { numeric: true, sensitivity: 'base' });
const DEFAULT_LIB = path.join(SERIES, 'tests', 'town', 'lib');
/** песочница студии: свои копии планов для проверки (в series студия не пишет) */
export const SANDBOX = path.join(DATA, 'stage-sandbox');
/** прежняя версия каждого изменённого плана (одна на план): «было» во вкладке «Вживую» */
export const PREV = path.join(DATA, 'stage-prev');
const FOLLOW_FILE = path.join(DATA, 'stage-follow.json');
const GROUP_TITLES = { scenes: 'Сцены серии (scenes)', 'stage-sandbox': 'Песочница студии' };

const isLib = (dir) => !!statSafe(path.join(dir, 'rigs.json'));
/** библиотека мира плана: поле lib/_lib плана, папка lib выше по дереву до series, иначе город series/tests/town/lib */
export function libFor(planFile, plan) {
  const own = plan && (typeof plan._lib === 'string' ? plan._lib : typeof plan.lib === 'string' ? plan.lib : null);
  if (own) { const p = path.resolve(path.dirname(planFile), own); if (isLib(p)) return p; }
  let dir = path.dirname(planFile);
  for (let i = 0; i < 6; i++) {
    const cand = path.join(dir, 'lib');
    if (isLib(cand)) return cand;
    if (path.resolve(dir).toLowerCase() === path.resolve(SERIES).toLowerCase()) break;
    const up = path.dirname(dir);
    if (up === dir) break;
    dir = up;
  }
  return DEFAULT_LIB;
}

function readHead(file) { try { return JSON.parse(fs.readFileSync(file, 'utf8').replace(/^﻿/, '')); } catch { return null; } }
/** заголовок плана для списка (название, планы, реплики, длина): план разбирается заново, только когда файл изменился —
 *  список планов спрашивают каждые 30 с и на каждой странице, а планов сотни (профиль сервера 26.11.2026: 1,3 с из 40) */
const HEADS = new Map();
function headOf(file, st) {
  const k = `${st.mtimeMs}:${st.size}`, was = HEADS.get(file);
  if (was?.k === k) return was.h;
  const plan = readHead(file);
  let dur = 0; for (const s of plan?.shots || []) dur += Number(s.dur) || 0;
  const libRef = plan && { _lib: plan._lib, lib: plan.lib };
  const h = { title: plan?.title || null, id: plan?.id || null, shots: plan?.shots?.length ?? null, lines: plan?.lines?.length ?? null, duration: Math.round(dur * 100) / 100, broken: !plan, libRef };
  HEADS.set(file, { k, h });
  return h;
}
const listDirs = (d) => { try { return fs.readdirSync(d, { withFileTypes: true }).filter((x) => x.isDirectory()).map((x) => x.name); } catch { return []; } };

/** все планы: series/scenes/*, series/<папка>/scenes/* (episode1, ep2-beach ...), песочница студии */
export function listPlans() {
  const out = [];
  const addDir = (group, groupTitle, scenesDir, relBase, root = SERIES) => {
    for (const name of listDirs(scenesDir).sort(natural)) {
      const file = path.join(scenesDir, name, 'plan.json');
      const st = statSafe(file);
      if (!st) continue;
      const h = headOf(file, st);
      const rel = `${relBase}/${name}`;
      const lib = libFor(file, h.libRef);
      out.push({
        rel, group, groupTitle, name, file, title: h.title, id: h.id, mtime: new Date(st.mtimeMs).toISOString(),
        shots: h.shots, lines: h.lines, duration: h.duration, broken: h.broken,
        lib, libUrl: fileUrl(lib), libName: path.relative(SERIES, lib).split(path.sep).join('/'),
        noteScene: group === 'scenes' ? name : `${group}/${name}`, root: root === SERIES ? 'series' : 'data',
      });
    }
  };
  addDir('scenes', GROUP_TITLES.scenes, path.join(SERIES, 'scenes'), 'scenes');
  for (const g of listDirs(SERIES).sort(natural)) {
    if (g === 'scenes' || g === 'tests' || g.startsWith('.')) continue;
    const sd = path.join(SERIES, g, 'scenes');
    if (statSafe(sd)) addDir(g, /^episode\d+$/i.test(g) ? `Эпизод ${g.replace(/\D+/g, '')} (${g})` : g, sd, `${g}/scenes`);
  }
  if (statSafe(SANDBOX)) addDir('stage-sandbox', GROUP_TITLES['stage-sandbox'], SANDBOX, 'stage-sandbox', DATA);
  if (statSafe(PREV)) addDir('stage-prev', 'Прежние версии (было)', PREV, 'stage-prev', DATA);
  return out;
}

// ---------------------------------------------------------------- код рисования движка для страницы
const MOUNTS = [
  ['/engine/render/', path.join(ENGINE, 'packages', 'render', 'src')],
  ['/engine/assets/', path.join(ENGINE, 'packages', 'assets', 'src')],
  ['/engine/schema/', path.join(ENGINE, 'packages', 'schema', 'src')],
  ['/engine/three/', path.join(ENGINE, 'node_modules', 'three')],
];
const MIME = { '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8', '.ts': 'text/javascript; charset=utf-8', '.json': 'application/json; charset=utf-8', '.wasm': 'application/wasm' };
const stripped = new Map();
function tsToJs(file, st) {
  const c = stripped.get(file);
  if (c && c.mtime === st.mtimeMs) return c.code;
  const code = stripTypeScriptTypes(fs.readFileSync(file, 'utf8'), { mode: 'strip' });
  stripped.set(file, { mtime: st.mtimeMs, code });
  return code;
}
/** GET /engine/...: true, если ответил */
export function serveEngine(req, res, pathname) {
  const m = MOUNTS.find(([p]) => pathname.startsWith(p));
  if (!m) return false;
  let rel;
  try { rel = decodeURIComponent(pathname.slice(m[0].length)); } catch { res.writeHead(400).end(); return true; }
  if (rel.includes('\\') || rel.includes('\0') || rel.split('/').includes('..')) { res.writeHead(404).end(); return true; }
  let file = path.join(m[1], ...rel.split('/').filter(Boolean));
  if (!isInside(file, m[1])) { res.writeHead(404).end(); return true; }
  let st = statSafe(file);
  if (!st || !st.isFile()) { for (const ext of ['.ts', '.js']) { const s2 = statSafe(file + ext); if (s2?.isFile()) { file += ext; st = s2; break; } } }
  if (!st || !st.isFile()) { res.writeHead(404, { 'content-type': 'text/plain; charset=utf-8' }).end(`нет ${pathname}`); return true; }
  const ext = path.extname(file).toLowerCase();
  const type = MIME[ext];
  if (!type) { res.writeHead(404).end(); return true; }
  const etag = `W/"${st.size.toString(16)}-${Math.floor(st.mtimeMs).toString(16)}"`;
  const head = { 'content-type': type, etag, 'cache-control': 'no-cache', 'x-content-type-options': 'nosniff' };
  if (req.headers['if-none-match'] === etag) { res.writeHead(304, head).end(); return true; }
  if (ext === '.ts') {
    let code;
    try { code = tsToJs(file, st); } catch (e) { res.writeHead(500, { 'content-type': 'text/plain; charset=utf-8' }).end(`не удалось снять типы с ${rel}: ${e.message}`); return true; }
    res.writeHead(200, head).end(req.method === 'HEAD' ? undefined : code);
    return true;
  }
  res.writeHead(200, { ...head, 'content-length': st.size });
  if (req.method === 'HEAD') { res.end(); return true; }
  fs.createReadStream(file).on('error', () => res.destroy()).pipe(res);
  return true;
}

// ---------------------------------------------------------------- менеджер: поток и слежка за планами
export function createStage({ broadcast = () => {}, log = () => {} } = {}) {
  let worker = null, readyP = null, seq = 0, startWarnings = [];
  const pending = new Map();
  const watched = new Map();   // rel -> { file, lib, version, fsw, timer, seen, size, mtime, lastAsk, reloadAt }

  function startWorker() {
    if (readyP) return readyP;
    readyP = new Promise((resolve, reject) => {
      const w = new Worker(new URL('./stage-worker.mjs', import.meta.url), { workerData: { engine: ENGINE }, stderr: true, stdout: true });
      worker = w;
      let ready = false;
      w.stderr.on('data', (d) => { const s = String(d); if (!/ExperimentalWarning|trace-warnings/.test(s)) log(`живая сцена: ${s.trim()}`); });
      w.stdout.on('data', (d) => log(`живая сцена: ${String(d).trim()}`));
      w.on('message', (m) => {
        if (m.ready) { ready = true; startWarnings = m.warnings || []; if (startWarnings.length) log(`живая сцена: ${startWarnings.join('; ')}`); resolve(w); return; }
        const p = pending.get(m.id);
        if (p) { pending.delete(m.id); clearTimeout(p.timer); p.resolve(m); }
      });
      const fail = (e) => {
        if (!w.stopping) log(`живая сцена: поток остановился: ${e?.message || e}`);
        if (worker === w) { worker = null; readyP = null; }
        for (const [id, p] of pending) { clearTimeout(p.timer); p.reject(new Error(`вычислитель кадров остановился: ${e?.message || e}`)); pending.delete(id); }
        if (!ready) reject(e instanceof Error ? e : new Error(String(e)));
      };
      w.on('error', fail);
      w.on('exit', (code) => fail(new Error(`код ${code}`)));
    });
    return readyP;
  }
  async function call(msg, timeoutMs = 30000) {
    const w = await startWorker();
    const id = ++seq;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => { pending.delete(id); reject(new Error('вычислитель кадров не ответил за 30 с')); }, timeoutMs);
      pending.set(id, { resolve, reject, timer });
      w.postMessage({ ...msg, id });
    });
  }
  async function restartWorker(why) {
    log(`живая сцена: перезапуск вычислителя (${why})`);
    const w = worker; worker = null; readyP = null;
    if (w) { w.stopping = true; await w.terminate().catch(() => {}); }
    for (const [rel, x] of watched) { x.version = null; }
    broadcast('stage', { engine: true, why, time: new Date().toISOString() });
  }

  // список планов читается не на каждый запрос кадров: раз в 3 с или когда план не нашёлся
  let planCache = { at: 0, list: [] };
  function planByRel(rel) {
    if (Date.now() - planCache.at > 3000) planCache = { at: Date.now(), list: listPlans() };
    let p = planCache.list.find((x) => x.rel === rel);
    if (!p) { planCache = { at: Date.now(), list: listPlans() }; p = planCache.list.find((x) => x.rel === rel); }
    return p || null;
  }

  // ---- слежка за файлом плана: fs.watch папки и опрос раз в 400 мс как запасной путь
  function watch(p) {
    let x = watched.get(p.rel);
    if (x) { x.lastAsk = Date.now(); return x; }
    x = { rel: p.rel, file: p.file, lib: p.lib, version: null, lastAsk: Date.now(), timer: null, retries: 0 };
    const st = statSafe(p.file); x.mtime = st?.mtimeMs; x.size = st?.size;
    try { x.fsw = fs.watch(path.dirname(p.file), (_e, name) => { if (!name || String(name).toLowerCase() === 'plan.json') changed(x, 'watch'); }); x.fsw.on('error', () => {}); } catch { /* опрос справится */ }
    watched.set(p.rel, x);
    return x;
  }
  function changed(x, via) {
    clearTimeout(x.timer);
    x.timer = setTimeout(() => reload(x, via), 120);
  }
  async function reload(x, via) {
    const st = statSafe(x.file);
    if (!st) { broadcast('stage', { plan: x.rel, error: 'plan.json пропал (переписывается?)' }); return; }
    x.mtime = st.mtimeMs; x.size = st.size;
    const t0 = Date.now();
    let r;
    try { r = await call({ op: 'open', file: x.file, lib: x.lib }); } catch (e) { r = { ok: false, error: e.message }; }
    if (!r.ok) {
      // план пишется прямо сейчас: читаем ещё раз чуть позже
      if (r.partial && x.retries < 10) { x.retries++; x.timer = setTimeout(() => reload(x, via), 250); return; }
      x.retries = 0;
      x.errored = true;
      broadcast('stage', { plan: x.rel, error: r.error, errors: r.errors, time: new Date().toISOString() });
      return;
    }
    x.retries = 0;
    if (r.meta.version === x.version) {
      // план снова читается тем же текстом, что был до сбоя: странице надо убрать ошибку
      if (x.errored) { x.errored = false; broadcast('stage', { plan: x.rel, version: x.version, recovered: true, time: new Date().toISOString() }); }
      return;
    }
    const first = x.version == null && !x.errored;
    x.errored = false;
    x.version = r.meta.version;
    if (!first) {
      log(`живая сцена: ${x.rel} изменён (${via}), версия ${x.version}, ${Date.now() - t0} мс`);
      broadcast('stage', { plan: x.rel, version: x.version, duration: r.meta.duration, shots: r.meta.shots.length, changedAt: new Date(st.mtimeMs).toISOString(), time: new Date().toISOString() });
    }
  }
  const poll = setInterval(() => {
    const now = Date.now();
    for (const [rel, x] of watched) {
      if (now - x.lastAsk > 3 * 3600 * 1000) { try { x.fsw?.close(); } catch { /* */ } watched.delete(rel); continue; }
      const st = statSafe(x.file);
      if (st && (st.mtimeMs !== x.mtime || st.size !== x.size)) changed(x, 'poll');
    }
  }, 400);
  poll.unref();

  // ---- код движка поменялся (другая сессия правит движок): вычислитель перезапускается, страница получает знак
  const engineWatch = [];
  let engineTimer = null, browserTimer = null;
  for (const [dir, browser] of [[path.join(ENGINE, 'packages', 'core', 'src'), false], [path.join(ENGINE, 'packages', 'backends', 'own', 'src'), false], [path.join(ENGINE, 'packages', 'assets', 'src'), false], [path.join(ENGINE, 'packages', 'render', 'src', 'browser'), true]]) {
    try {
      const w = fs.watch(dir, { recursive: true }, (_e, name) => {
        if (!name || !/\.ts$/.test(String(name))) return;
        if (browser) { clearTimeout(browserTimer); browserTimer = setTimeout(() => broadcast('stage', { engineBrowser: true, file: String(name), time: new Date().toISOString() }), 1500); }
        else { clearTimeout(engineTimer); engineTimer = setTimeout(() => restartWorker(`изменён ${String(name)}`), 2500); }
      });
      w.on('error', () => {});
      engineWatch.push(w);
    } catch { /* нет папки: движок другой версии */ }
  }

  // ---- «следить за агентом»: любой plan.json серии и песочницы. Без вычислителя и видеокарты: только чтение JSON
  // и сравнение планов (shots) по тексту, чтобы вкладка «Вживую» открыла план и встала на первый изменённый план.
  const follow = { history: (() => { try { const h = JSON.parse(fs.readFileSync(FOLLOW_FILE, 'utf8')); return Array.isArray(h) ? h.slice(0, 40) : []; } catch { return []; } })(), snaps: new Map(), timers: new Map(), last: null, files: [], filesAt: 0 };
  const PLAN_RE = /(^|[\\/])scenes[\\/][^\\/]+[\\/]plan\.json$/i;
  function snapOf(file) {
    let text;
    try { text = fs.readFileSync(file, 'utf8').replace(/^﻿/, ''); } catch { return null; }
    let plan; try { plan = JSON.parse(text); } catch { return { partial: true }; }
    const shots = (plan.shots || []).map((s) => JSON.stringify(s));
    const starts = []; let acc = 0; for (const s of plan.shots || []) { starts.push(acc); acc += Number(s.dur) || 0; }
    const lines = (plan.lines || []).map(({ t: _t, ...l }) => JSON.stringify(l));
    const lineObj = plan.lines || [];
    const shotObj = plan.shots || [];
    const lineT = (plan.lines || []).map((l) => Number(l.t) || 0);
    const { shots: _s, lines: _l, ...rest } = plan;
    return { text, shots, starts, lines, lineT, lineObj, shotObj, rest: JSON.stringify(rest), title: plan.title || plan.id || null };
  }
  /** какие планы (1..N) изменились: сами shots, реплики в их времени; остальное (cast, captions ...) не привязано к плану */
  function diffSnaps(a, b) {
    const changed = new Set();
    const n = Math.max(a.shots.length, b.shots.length);
    for (let i = 0; i < n; i++) if (a.shots[i] !== b.shots[i]) changed.add(Math.min(i, b.shots.length - 1));
    const shotAt = (t) => { let i = 0; while (i + 1 < b.starts.length && t >= b.starts[i + 1] - 1e-6) i++; return i; };
    const oldLines = new Set(a.lines);
    let linesChanged = 0;
    b.lines.forEach((l, i) => { if (!oldLines.has(l)) { linesChanged++; changed.add(shotAt(b.lineT[i])); } });
    if (a.lines.length > b.lines.length) linesChanged += a.lines.length - b.lines.length;
    const list = [...changed].filter((i) => i >= 0).sort((x, y) => x - y);
    return { list, linesChanged, other: a.rest !== b.rest, shotsBefore: a.shots.length, shotsAfter: b.shots.length };
  }
  const num = (v) => String(Math.round(Number(v) * 100) / 100).replace('.', ',');
  const eq = (x, y) => JSON.stringify(x) === JSON.stringify(y);
  const arrow = (x, y) => `${x ?? '-'} → ${y ?? '-'}`;
  function describeShot(a = {}, b = {}) {
    const out = [];
    if (!eq(a.dur, b.dur)) out.push(`длина ${num(a.dur || 0)} → ${num(b.dur || 0)} с`);
    const ca = a.cam || a.camera || {}, cb = b.cam || b.camera || {};
    if (!eq(ca, cb)) {
      const bits = [];
      if (!eq(ca.on, cb.on)) bits.push(`на ${arrow(ca.on, cb.on)}`);
      if (!eq(ca.move, cb.move)) bits.push(`движение ${arrow(ca.move, cb.move)}`);
      if (!eq(ca.fov, cb.fov)) bits.push(`угол ${arrow(ca.fov, cb.fov)}`);
      if (!eq(ca.eye, cb.eye) || !eq(ca.look, cb.look)) bits.push('точка съёмки');
      out.push(`камера: ${bits.length ? bits.join(', ') : 'изменена'}`);
    }
    const aa = a.actors || {}, ab = b.actors || {};
    for (const id of Object.keys(ab)) if (!aa[id]) out.push(`+${id} в кадре`);
    for (const id of Object.keys(aa)) if (!ab[id]) out.push(`-${id} из кадра`);
    for (const id of Object.keys(ab)) {
      const x = aa[id], y = ab[id];
      if (!x || eq(x, y)) continue;
      const bits = [];
      if (!eq(x.pose, y.pose)) bits.push(`поза ${arrow(x.pose, y.pose)}`);
      if (!eq(x.face, y.face)) bits.push(`лицо ${arrow(x.face, y.face)}`);
      if (!eq(x.place, y.place)) bits.push('место');
      if (!eq(x.act, y.act)) bits.push(`действия (${(x.act || []).length} → ${(y.act || []).length})`);
      for (const k of Object.keys({ ...x, ...y })) if (!['pose', 'face', 'place', 'act'].includes(k) && !eq(x[k], y[k])) bits.push(k);
      out.push(`${id}: ${bits.join(', ')}`);
    }
    const kinds = (list) => { const m = new Map(); for (const e of list || []) { const k = e.type || e.kind || '?'; m.set(k, (m.get(k) || 0) + 1); } return m; };
    if (!eq(a.fx, b.fx)) {
      const ka = kinds(a.fx), kb = kinds(b.fx), bits = [];
      for (const [k, n] of kb) if ((ka.get(k) || 0) < n) bits.push(`+${k}`);
      for (const [k, n] of ka) if ((kb.get(k) || 0) < n) bits.push(`-${k}`);
      out.push(`эффекты: ${bits.length ? bits.join(' ') : 'время или место'}`);
    }
    if (!eq(a.props, b.props)) out.push(`предметы${(a.props || []).length !== (b.props || []).length ? ` ${(a.props || []).length} → ${(b.props || []).length}` : ': место или размер'}`);
    if (!eq(a.light, b.light)) out.push(`свет ${arrow(a.light, b.light)}`);
    for (const k of Object.keys({ ...a, ...b })) if (!['dur', 'cam', 'camera', 'actors', 'fx', 'props', 'light'].includes(k) && !eq(a[k], b[k])) out.push(`${k} изменено`);
    return out;
  }
  function describe(was, now, list) {
    const shotAt = (t) => { let i = 0; while (i + 1 < now.starts.length && t >= now.starts[i + 1] - 1e-6) i++; return i; };
    const oldLines = new Set(was.lines), newLines = new Set(now.lines);
    return list.slice(0, 6).map((i) => {
      const items = i < now.shotObj.length && was.shotObj[i] !== undefined ? describeShot(was.shotObj[i], now.shotObj[i]) : i >= was.shotObj.length ? ['новый план'] : [];
      now.lineObj.forEach((l, k) => { if (!oldLines.has(now.lines[k]) && shotAt(now.lineT[k]) === i) items.push(`реплика ${l.who}: «${String(l.text || '').slice(0, 60)}»`); });
      return { shot: i + 1, items: items.slice(0, 8) };
    }).concat(was.lines.some((l) => !newLines.has(l)) ? [{ shot: null, items: [`убрано реплик: ${was.lines.filter((l) => !newLines.has(l)).length}`] }] : []);
  }
  /** «было»: прежний текст плана в data/stage-prev/<группа>__<сцена>/plan.json, с той же библиотекой мира */
  function savePrev(rel, file, was) {
    try {
      const plan = JSON.parse(was.text);
      plan._lib = libFor(file, plan);
      plan.title = `было: ${plan.title || plan.id || rel}`;
      plan._of = rel;
      const dir = path.join(PREV, rel.replace(/\//g, '__'));
      fs.mkdirSync(dir, { recursive: true });
      fs.writeFileSync(path.join(dir, 'plan.json'), JSON.stringify(plan));
      return `stage-prev/${rel.replace(/\//g, '__')}`;
    } catch { return null; }
  }
  function relOf(file) {
    const abs = path.resolve(file);
    if (isInside(abs, SANDBOX)) return `stage-sandbox/${path.basename(path.dirname(abs))}`;
    const parts = path.relative(SERIES, abs).split(path.sep);
    if (parts.length === 3 && parts[0] === 'scenes') return `scenes/${parts[1]}`;
    if (parts.length === 4 && parts[1] === 'scenes') return `${parts[0]}/scenes/${parts[2]}`;
    return null;
  }
  // кто правил, по ленте events.jsonl (роботы «Студия: ...» отзываются на правку сами и не считаются):
  //   plan   событие --stage plan по этой сцене за 20 мин (точно, с текстом «что ставлю»)
  //   scene  любое событие сессии по этой сцене за 20 мин (точно)
  //   recent событие сессии по этой сцене за 6 ч (вероятно)
  //   group  событие сессии по этой серии (ep2-beach, episode1 ...) за 6 ч (вероятно)
  function whoChanged(rel) {
    const p = rel.split('/'), name = p[p.length - 1], group = p.length === 3 ? p[0] : null;
    const keys = new Set([rel, name, group ? `${group}/${name}` : name].filter(Boolean));
    let text = '';
    try {
      const fd = fs.openSync(path.join(DATA, 'events.jsonl'), 'r');
      try { const size = fs.fstatSync(fd).size, len = Math.min(size, 2 * 1024 * 1024), buf = Buffer.alloc(len); fs.readSync(fd, buf, 0, len, size - len); text = buf.toString('utf8'); } finally { fs.closeSync(fd); }
    } catch { return null; }
    const now = Date.now(), near = now - 20 * 60 * 1000, far = now - 6 * 3600 * 1000;
    let scene = null, recent = null, grp = null;
    for (const line of text.split('\n').reverse()) {
      if (!line.startsWith('{')) continue;
      let e; try { e = JSON.parse(line); } catch { continue; }
      const t = Date.parse(e.time);
      if (t < far) break;
      if (!e.session || e.session === 'без имени' || /^Студия:/i.test(e.session) || e.source === 'owner' || e.source === 'manager') continue;
      const sc = e.scene != null ? String(e.scene) : '';
      const one = (via) => ({ session: e.session, message: via === 'plan' ? e.message || null : null, time: e.time, via, sure: via === 'plan' || via === 'scene' });
      if (keys.has(sc)) {
        if (t >= near && e.stage === 'plan') return one('plan');
        if (t >= near) scene ||= one('scene'); else recent ||= one('recent');
      } else if (group && (sc === group || sc.startsWith(group + '/'))) grp ||= one('group');
    }
    return scene || recent || grp;
  }
  const agentOf = (name) => { if (!name) return null; const a = loadAgents()[name]; return a ? { tool: a.tool || null, model: a.model || null } : null; };
  function followCheck(file) {
    const rel = relOf(file);
    if (!rel) return;
    const now = snapOf(file);
    if (!now) return;
    if (now.partial) { clearTimeout(follow.timers.get(file)); follow.timers.set(file, setTimeout(() => followCheck(file), 300)); return; }
    const was = follow.snaps.get(file);
    follow.snaps.set(file, now);
    if (was && was.text === now.text) return;   // переписан тем же текстом: ничего не ставили
    const d = was ? diffSnaps(was, now) : { list: [0], linesChanged: 0, other: true, shotsBefore: 0, shotsAfter: now.shots.length, fresh: true };
    const details = was ? describe(was, now, d.list) : [];
    const prev = was && d.list.length ? savePrev(rel, file, was) : null;
    const who = whoChanged(rel);
    const st = statSafe(file);
    follow.last = {
      follow: true, plan: rel, title: now.title, shot: (d.list[0] ?? 0) + 1, changed: d.list.slice(0, 40).map((i) => i + 1), changedCount: d.list.length,
      details, prev, linesChanged: d.linesChanged, other: d.other, shotsBefore: d.shotsBefore, shotsAfter: d.shotsAfter, fresh: !!d.fresh,
      session: who?.session || null, message: who?.message || null, sessionVia: who?.via || null, sessionSure: !!who?.sure, agent: agentOf(who?.session),
      changedAt: st ? new Date(st.mtimeMs).toISOString() : null, time: new Date().toISOString(),
    };
    follow.history.unshift(follow.last); follow.history.length = Math.min(follow.history.length, 40);
    try { fs.writeFileSync(FOLLOW_FILE, JSON.stringify(follow.history)); } catch { /* */ }
    broadcast('stage', follow.last);
  }
  function followSoon(file) { clearTimeout(follow.timers.get(file)); follow.timers.set(file, setTimeout(() => { follow.timers.delete(file); followCheck(file); }, 900)); }   // 0,9 с тишины: генераторы пишут план в два захода (part*.py, потом auto-effects.mjs)
  const planFiles = () => { if (Date.now() - follow.filesAt > 30000) { follow.files = listPlans().filter((p) => p.group !== 'stage-prev').map((p) => p.file); follow.filesAt = Date.now(); } return follow.files; };
  for (const f of planFiles()) { const s = snapOf(f); if (s && !s.partial) follow.snaps.set(f, s); }
  const followWatch = [], followRoots = new Set();
  function watchRoot(root) {
    if (followRoots.has(root) || !statSafe(root)) return;
    try {
      const w = fs.watch(root, { recursive: true }, (_e, name) => { if (name && PLAN_RE.test(String(name))) { follow.filesAt = 0; followSoon(path.join(root, String(name))); } });
      w.on('error', () => { followRoots.delete(root); try { w.close(); } catch { /* */ } });
      followWatch.push(w); followRoots.add(root); follow.filesAt = 0;   // новая папка: список планов перечитать сразу
    } catch { /* опрос справится */ }
  }
  const followMtime = new Map();
  const followPoll = setInterval(() => {
    watchRoot(SERIES); watchRoot(SANDBOX);   // песочницы могло не быть при запуске
    for (const f of planFiles()) {
      const st = statSafe(f); if (!st) continue;
      const k = `${st.mtimeMs}:${st.size}`, was = followMtime.get(f);
      followMtime.set(f, k);
      if (follow.timers.has(f)) continue;
      if ((was && was !== k) || (!was && !follow.snaps.has(f))) followSoon(f);   // правка или новый план
    }
  }, 1500);
  watchRoot(SERIES); watchRoot(SANDBOX);
  followPoll.unref();

  // ---- API
  async function meta(rel) {
    const p = planByRel(rel);
    if (!p) { const e = new Error(`нет плана ${rel}`); e.status = 404; throw e; }
    const x = watch(p);
    let r = await call({ op: 'open', file: p.file, lib: p.lib });
    if (!r.ok && r.partial) { await new Promise((res) => setTimeout(res, 300)); r = await call({ op: 'open', file: p.file, lib: p.lib }); }
    if (!r.ok) { x.errored = true; const e = new Error(r.error); e.status = 422; e.errors = r.errors; throw e; }
    x.version = r.meta.version;
    x.errored = false;
    const lines = r.meta.lines.map((l) => ({ ...l, voiceUrl: l.voice ? fileUrl(l.voice) : null }));
    return { ...r.meta, lines, plan: { rel: p.rel, group: p.group, groupTitle: p.groupTitle, name: p.name, noteScene: p.noteScene, file: p.file, url: fileUrl(p.file), mtime: p.mtime }, lib: { path: p.lib, url: p.libUrl, name: p.libName } };
  }
  async function frames(rel, version, from, count) {
    const p = planByRel(rel);
    if (!p) { const e = new Error(`нет плана ${rel}`); e.status = 404; throw e; }
    watch(p);
    const r = await call({ op: 'frames', file: p.file, lib: p.lib, version, from, count });
    if (!r.ok) { const e = new Error(r.error); e.status = 422; throw e; }
    if (r.stale) return JSON.stringify({ stale: true, version: r.version });
    return r.json;
  }
  return {
    listPlans,
    meta, frames,
    status: () => ({ worker: !!worker, warnings: startWarnings, watched: [...watched.values()].map((x) => ({ rel: x.rel, version: x.version })), follow: follow.last || follow.history[0] || null, followHistory: follow.history, agents: Object.fromEntries(Object.entries(loadAgents()).map(([n, a]) => [n, { tool: a.tool || null, model: a.model || null }])) }),
    close() { clearInterval(poll); clearInterval(followPoll); for (const w of followWatch) try { w.close(); } catch { /* */ } for (const w of engineWatch) try { w.close(); } catch { /* */ } for (const x of watched.values()) try { x.fsw?.close(); } catch { /* */ } worker?.terminate(); },
  };
}
