// Живая сцена без рендера: список планов серии, библиотека мира для плана, поток-вычислитель кадров (stage-worker.mjs),
// слежка за plan.json (перезагрузка за доли секунды, место в сцене сохраняется), раздача кода рисования движка
// странице (/engine/...: TypeScript без типов на лету, three из node_modules), как это делает cartoon-studio.ts движка.
import fs from 'node:fs';
import path from 'node:path';
import { Worker } from 'node:worker_threads';
import { stripTypeScriptTypes } from 'node:module';
import { SERIES, ENGINE, DATA, fileUrl, statSafe, isInside } from './common.mjs';

const natural = (a, b) => a.localeCompare(b, 'ru', { numeric: true, sensitivity: 'base' });
const DEFAULT_LIB = path.join(SERIES, 'tests', 'town', 'lib');
/** песочница студии: свои копии планов для проверки (в series студия не пишет) */
export const SANDBOX = path.join(DATA, 'stage-sandbox');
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
const listDirs = (d) => { try { return fs.readdirSync(d, { withFileTypes: true }).filter((x) => x.isDirectory()).map((x) => x.name); } catch { return []; } };

/** все планы: series/scenes/*, series/<папка>/scenes/* (episode1, ep2-beach ...), песочница студии */
export function listPlans() {
  const out = [];
  const addDir = (group, groupTitle, scenesDir, relBase, root = SERIES) => {
    for (const name of listDirs(scenesDir).sort(natural)) {
      const file = path.join(scenesDir, name, 'plan.json');
      const st = statSafe(file);
      if (!st) continue;
      const plan = readHead(file);
      let dur = 0; for (const s of plan?.shots || []) dur += Number(s.dur) || 0;
      const rel = `${relBase}/${name}`;
      const lib = libFor(file, plan);
      out.push({
        rel, group, groupTitle, name, file, title: plan?.title || null, id: plan?.id || null, mtime: new Date(st.mtimeMs).toISOString(),
        shots: plan?.shots?.length ?? null, lines: plan?.lines?.length ?? null, duration: Math.round(dur * 100) / 100, broken: !plan,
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
    status: () => ({ worker: !!worker, warnings: startWarnings, watched: [...watched.values()].map((x) => ({ rel: x.rel, version: x.version })) }),
    close() { clearInterval(poll); for (const w of engineWatch) try { w.close(); } catch { /* */ } for (const x of watched.values()) try { x.fsw?.close(); } catch { /* */ } worker?.terminate(); },
  };
}
